# EduSmart ENSPD

Plateforme de cours en ligne de l'École Nationale Supérieure Polytechnique de Douala.
Documentation : [CLAUDE.md](CLAUDE.md), [docs/SPEC.md](docs/SPEC.md), [docs/PLAN.md](docs/PLAN.md), [docs/DESIGN.md](docs/DESIGN.md).

## Prérequis

Python 3.12 et [uv](https://docs.astral.sh/uv/), Node 22, Docker + Compose.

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
```

## Production (Docker Compose)

```bash
cp .env.example .env    # ENV=prod, JWT_SECRET, FRONTEND_ORIGIN, clés IA
docker compose up --build -d
curl http://localhost:8080/api/health   # vivant
curl http://localhost:8080/api/ready    # base et sauvegardes
cd frontend && npx playwright test      # parcours e2e + captures
```

Seul nginx (port 8080) est exposé ; il sert l'interface et relaie `/api` vers FastAPI.
La terminaison TLS (HTTPS) est à faire sur le reverse-proxy du serveur de l'école.

## Sauvegardes

- Automatique chaque jour à `BACKUP_HOUR` (heure de Douala), dans `./backups`, avec les `BACKUP_KEEP` dernières conservées.
- Chaque sauvegarde est vérifiée (`PRAGMA integrity_check`) avant d'être gardée.
- Sauvegarde immédiate : `docker compose exec backend python scripts/backup_now.py`

### Restauration

```bash
docker compose stop backend
docker compose run --rm backend python scripts/restore.py /app/backups/edusmart-AAAAMMJJ-HHMMSS-ffffff.db
docker compose start backend
```

L'ancienne base n'est jamais supprimée : elle est renommée en `edusmart.db.avant-restauration-<horodatage>`.
