import { defineConfig } from "@playwright/test";

// Pile complète sans Docker : FastAPI (uvicorn) + build de prod servi par vite preview,
// avec /api relayé et les en-têtes de security-headers.conf (comme nginx en production).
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
      command: "uv run --frozen alembic upgrade head && uv run --frozen uvicorn app.main:app --port 8000",
      cwd: "../backend",
      url: "http://127.0.0.1:8000/health",
      env: {
        ENV: "test",
        DATABASE_URL: `sqlite:///${db}/edusmart.db`,
        BACKUP_DIR: `${db}/backups`,
        SCHEDULER_ENABLED: "false",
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
