#!/usr/bin/env bash
# Lance EduSmart en local avec les données de démonstration, en une commande : ./demarrer.sh
# Prérequis : Python 3.12 + uv, Node 22. Ctrl+C arrête tout.
set -euo pipefail
cd "$(dirname "$0")"

for outil in uv npm; do
  command -v "$outil" >/dev/null || { echo "Il manque « $outil » (voir README, section Examinateur)."; exit 1; }
done

# Avec la clé dotenvx (poste du porteur du projet) : secrets du .env déchiffrés, IA active.
# Sans elle (examinateur) : mode développement, secret JWT aléatoire, IA désactivée.
if [[ -f .env.keys ]] && command -v dotenvx >/dev/null; then
  avec_env=(dotenvx run -q -f ../.env --)
else
  export ENV=dev
  avec_env=()
fi

echo "› Backend : dépendances, base, données de démonstration"
(cd backend && uv sync -q && mkdir -p data \
  && "${avec_env[@]}" uv run alembic upgrade head \
  && "${avec_env[@]}" uv run python scripts/demo.py)

echo "› Frontend : dépendances"
[[ -d frontend/node_modules ]] || (cd frontend && npm ci --no-audit --no-fund)

trap 'kill 0' EXIT
# Sans rechargement automatique : en mode dev le secret JWT change à chaque redémarrage.
(cd backend && exec "${avec_env[@]}" uv run uvicorn app.main:app --host 127.0.0.1 --port 8000) &
(cd frontend && exec npm run dev -- --host 127.0.0.1 --port 5173 --strictPort) &
sleep 3
echo
echo "  EduSmart est prêt : http://127.0.0.1:5173   (Ctrl+C pour arrêter)"
echo "  Mot de passe de tous les comptes : pluie-de-mangues-a-bonamoussadi"
echo
wait
