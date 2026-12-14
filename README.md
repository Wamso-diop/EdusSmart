# EduSmart ENSPD

Plateforme de cours en ligne de l'École Nationale Supérieure Polytechnique de Douala.
Documentation : [CLAUDE.md](CLAUDE.md), [docs/SPEC.md](docs/SPEC.md), [docs/PLAN.md](docs/PLAN.md), [docs/DESIGN.md](docs/DESIGN.md).

## Prérequis

Python 3.12 et [uv](https://docs.astral.sh/uv/), Node 22. En production : nginx.

## Développement

```bash
cp .env.example .env

# backend (http://localhost:8000, docs sur /docs)
cd backend && uv sync && uv run alembic upgrade head && uv run fastapi dev app/main.py

# frontend (http://localhost:5173, /api relayé vers le backend)
cd frontend && npm install && npm run dev
```

## Vérifications (identiques à la CI)

```bash
cd backend
uv run ruff check . && uv run ruff format --check .
uv run pytest --cov=app
uv run alembic upgrade head && uv run alembic downgrade base && uv run alembic upgrade head
uv export --frozen --no-dev --no-hashes --no-emit-project -o /tmp/req.txt && uv run pip-audit --strict -r /tmp/req.txt

cd ../frontend
npm run gen:api      # régénère le client TS depuis l'OpenAPI (doit laisser git sans diff)
npm run lint && npm run typecheck && npm test
npm run build && npm run size && npm audit --audit-level=high
npx playwright test  # démarre uvicorn + vite preview, parcours e2e + captures
```

## Production (serveur de l'école, sans Docker)

Code dans `/opt/edusmart`, compte système dédié `edusmart` :

```bash
sudo useradd --system --home /opt/edusmart --shell /usr/sbin/nologin edusmart
cp .env.example .env    # ENV=prod, JWT_SECRET : python3 -c "import secrets; print(secrets.token_urlsafe(48))"
                        # FRONTEND_ORIGIN : l'URL https réelle (sans effet en prod pour l'instant)
chmod 600 .env

# backend : si le serveur n'a pas Python 3.12, uv le télécharge DANS /opt/edusmart
# (pas dans un dossier personnel, que le service ne peut pas lire)
cd backend && UV_PYTHON_INSTALL_DIR=/opt/edusmart/python uv sync --frozen --no-dev && mkdir -p data backups && cd ..
sudo chown -R edusmart:edusmart /opt/edusmart/backend/data /opt/edusmart/backend/backups /opt/edusmart/.env
sudo cp deploy/edusmart-backend.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now edusmart-backend
# migrations au démarrage, redémarrage automatique (Restart=always), fichiers en 600 (UMask=0077)

# frontend : build statique servi par nginx
cd frontend && npm ci && npm run build
sudo mkdir -p /var/www/edusmart && sudo cp -r dist/. /var/www/edusmart/
sudo cp security-headers.conf /etc/nginx/snippets/edusmart-security-headers.conf
sudo cp nginx.conf /etc/nginx/sites-available/edusmart   # puis activer le site et recharger nginx

curl http://127.0.0.1:8080/api/health   # vivant
curl http://127.0.0.1:8080/api/ready    # base et sauvegardes
```

- **`ENV=prod` est obligatoire** sur le serveur : sans lui, `/docs` est public et la clé JWT est aléatoire.
- Le backend et nginx n'écoutent que sur `127.0.0.1`. **HTTPS** : à faire sur le reverse-proxy de l'école, qui relaie vers `127.0.0.1:8080` ; ajouter alors dans `nginx.conf` `set_real_ip_from <IP du proxy>; real_ip_header X-Forwarded-For;`.
- `data/` et `backups/` sont hors du dossier servi par nginx et lisibles par le seul compte `edusmart` (mode 600).
- Journaux : `journalctl -u edusmart-backend` (JSON).
- Le backend passe la base en mode 600 au démarrage : elle doit appartenir au compte `edusmart` (ne jamais lancer le backend en root).

## Sauvegardes

- Automatique chaque jour à `BACKUP_HOUR` (heure de Douala), dans `backend/backups/`, en gardant les `BACKUP_KEEP` dernières.
- Chaque sauvegarde est vérifiée (`PRAGMA integrity_check`) avant d'être gardée.
- Sauvegarde immédiate : `cd /opt/edusmart/backend && sudo -u edusmart .venv/bin/python scripts/backup_now.py`
- Copier régulièrement `backend/backups/` hors du serveur : un disque perdu emporte sinon la base et ses sauvegardes.

### Restauration

```bash
sudo systemctl stop edusmart-backend   # obligatoire : la restauration est refusée sinon
cd /opt/edusmart/backend && sudo -u edusmart .venv/bin/python scripts/restore.py backups/edusmart-AAAAMMJJ-HHMMSS-ffffff.db
sudo systemctl start edusmart-backend
```

L'ancienne base n'est jamais supprimée : elle est renommée en `edusmart.db.avant-restauration-<horodatage>`.
