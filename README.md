# EduSmart ENSPD

Plateforme de cours en ligne de l'École Nationale Supérieure Polytechnique de Douala.
Documentation : [CLAUDE.md](CLAUDE.md), [docs/SPEC.md](docs/SPEC.md), [docs/PLAN.md](docs/PLAN.md), [docs/DESIGN.md](docs/DESIGN.md).

## Examinateur : lancer en une commande

Il faut **Python 3.12**, **[uv](https://docs.astral.sh/uv/getting-started/installation/)** et
**Node 22** (avec npm). Docker et les clés secrètes ne sont pas nécessaires.

```bash
./demarrer.sh
```

Au premier lancement, la commande installe les dépendances (quelques minutes), crée la base et
charge les données de démonstration. Il suffit ensuite d'ouvrir **http://127.0.0.1:5173**.
Les ports 8000 et 5173 doivent être libres. `Ctrl+C` arrête tout. On peut relancer : ce qui existe
déjà est gardé. Les séances de démonstration ne sont planifiées que s'il n'y en a aucune depuis
les 12 dernières heures. Pour retrouver des cours qui commencent dans 2 minutes, repartir de zéro (voir plus bas).

**Mot de passe de tous les comptes : `pluie-de-mangues-a-bonamoussadi`**

| Rôle | Identifiant | Ce qu'on y voit |
|---|---|---|
| Étudiante, GIT génie logiciel 3 | `DEMO-ETU` | cours, CC, résultats, présences |
| Délégué, GL 3 | `DEMO-DEL` | idem, avec les droits du délégué |
| Étudiante, tronc commun 1 | `DEMO-TC1` | cours et CC du tronc commun |
| Étudiant, tronc commun 2 | `DEMO-TC2` | cours du niveau 2 |
| Enseignante, GL 3 | `enseignant@demo.edusmart` | salle de cours, CC, correction |
| Enseignant, tronc commun | `enseignant2@demo.edusmart` | salle de cours, CC du tronc commun |
| Responsable de filière | `resp.filiere@demo.edusmart` | inscriptions à valider |
| Chef de département | `chef.departement@demo.edusmart` | vue du département |
| Scolarité | `scolarite@demo.edusmart` | grille, justificatifs, comptes |
| Administrateur | `admin@demo.edusmart` | tout, dont la planification |

Les autres étudiants de GL 3 sont `DEMO-ETU2`, `DEMO-ETU3` et `DEMO-ETU4`.

**Parcours conseillé** (deux navigateurs, ou une fenêtre privée pour le second compte) :

1. **Cours en ligne.** Deux cours commencent **2 minutes après le lancement** : « Réseaux LAN »
   (GL 3) et « Analyse réelle 1 » (tronc commun). L'enseignant ouvre la salle depuis son accueil.
   L'étudiant la rejoint : vidéo Jitsi, questions, discussion et présence automatique. La vidéo a
   besoin d'Internet.
2. **Contrôle continu.** `DEMO-TC1` passe le « CC1 Analyse réelle 1 », ouvert 90 minutes.
   `enseignant2@demo.edusmart` le corrige puis publie les résultats. Côté GL 3, le « CC0 Rappels »
   est déjà corrigé et publié : voir les résultats avec `DEMO-ETU`.
3. **Recherche et notifications.** `Ctrl K` (ou la loupe sur mobile) cherche un cours, un CC ou une
   page. La cloche montre les notifications du compte connecté.
4. **Mobile.** L'interface est conçue pour 360 px : outils du navigateur, mode appareil.

Les résumés et la correction assistée par IA sont désactivés sans clés. L'application l'indique et
reste utilisable. Les données de démonstration sont dans `backend/data/edusmart.db` : supprimer ce
fichier puis relancer repart de zéro.

## Prérequis

Python 3.12 et [uv](https://docs.astral.sh/uv/), Node 22, [dotenvx](https://dotenvx.com) pour les
secrets. En production : nginx.

## Secrets (dotenvx)

Les secrets du `.env` (`JWT_SECRET`, clés IA) sont **chiffrés** par dotenvx ; le reste reste lisible.
La clé de déchiffrement est dans `.env.keys`, ignoré par Git : à garder en lieu sûr, jamais envoyée.

```bash
curl -sfS "https://dotenvx.sh/install.sh" | sh -s -- --directory="$HOME/.local/bin"   # installation
cp .env.example .env                                   # puis remplir les valeurs
dotenvx encrypt -f .env -k JWT_SECRET -k GEMINI_API_KEY -k MISTRAL_API_KEY -k GROQ_API_KEY
dotenvx set GEMINI_API_KEY "…" -f .env                 # changer un secret (il reste chiffré)
```

Le backend ne lit aucun fichier : il est toujours lancé par `dotenvx run`, qui déchiffre.

## Développement

```bash
# backend (http://localhost:8000, docs sur /docs)
cd backend && uv sync
dotenvx run -f ../.env -- uv run alembic upgrade head
dotenvx run -f ../.env -- uv run fastapi dev app/main.py
dotenvx run -f ../.env -- uv run python scripts/seed_cc.py   # facultatif : CC de démo (après seed.py et une séance planifiée)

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
sudo curl -sfS "https://dotenvx.sh/install.sh" | sudo sh          # dotenvx dans /usr/local/bin
dotenvx encrypt -f .env -k JWT_SECRET -k GEMINI_API_KEY -k MISTRAL_API_KEY -k GROQ_API_KEY
# Clé de déchiffrement : lisible par root seul, lue par systemd (EnvironmentFile)
sudo install -d -m 700 /etc/edusmart
grep DOTENV_PRIVATE_KEY .env.keys | sudo tee /etc/edusmart/cle-dotenvx >/dev/null
sudo chmod 600 /etc/edusmart/cle-dotenvx && shred -u .env.keys   # copie de secours hors du serveur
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
