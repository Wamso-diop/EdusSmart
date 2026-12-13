import { defineConfig } from "@playwright/test";

// Cible la stack Docker Compose (nginx + FastAPI), comme en production.
export default defineConfig({
  testDir: "e2e",
  outputDir: "test-results",
  use: { baseURL: process.env.E2E_BASE_URL ?? "http://localhost:8080" },
  projects: [
    { name: "mobile-360", use: { viewport: { width: 360, height: 760 } } },
    { name: "desktop-1280", use: { viewport: { width: 1280, height: 800 } } },
  ],
});
