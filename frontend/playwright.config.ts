import { defineConfig } from "@playwright/test";

// Pile complète sans Docker : FastAPI (uvicorn) + build de prod servi par vite preview,
// avec /api relayé et les en-têtes de security-headers.conf (comme nginx en production).
import { MDP_DEMO } from "./e2e/comptes";

const db = "../frontend/test-results/e2e-data";

export default defineConfig({
  testDir: "e2e",
  outputDir: "test-results/run",
  // Chromium complet en mode headless : une seule installation de navigateur à télécharger.
  use: { baseURL: "http://127.0.0.1:4173", channel: "chromium" },
  projects: [
    { name: "mobile-360", use: { viewport: { width: 360, height: 760 } } },
    { name: "desktop-1280", use: { viewport: { width: 1280, height: 800 } } },
  ],
  webServer: [
    {
      // Base neuve à chaque lancement, puis un compte de démonstration par rôle (scripts/seed.py).
      command: `rm -rf ${db} && uv run --frozen alembic upgrade head && uv run --frozen python scripts/seed.py --mot-de-passe "${MDP_DEMO}" && uv run --frozen uvicorn app.main:app --port 8000`,
      cwd: "../backend",
      url: "http://127.0.0.1:8000/health",
      env: {
        ENV: "test",
        DATABASE_URL: `sqlite:///${db}/edusmart.db`,
        BACKUP_DIR: `${db}/backups`,
        SCHEDULER_ENABLED: "false",
        // Le relais de vite preview ne transmet pas l'IP du client : toute la suite partage une adresse.
        // La limite par IP est prouvée par les tests du backend (tests/test_auth.py).
        IP_TENTATIVES_MAX: "1000",
      },
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: "npm run build && npm run preview",
      url: "http://127.0.0.1:4173",
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
