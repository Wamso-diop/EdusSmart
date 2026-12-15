/// <reference types="vitest/config" />
import { readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// En-têtes de sécurité : source unique security-headers.conf (nginx en prod, vite preview en e2e).
const headersConf = readFileSync("security-headers.conf", "utf8");
const headerLines = [...headersConf.matchAll(/^add_header (\S+) "((?:[^"\\]|\\.)*)"/gm)];
if (headerLines.length !== (headersConf.match(/^\s*add_header/gm) ?? []).length) {
  throw new Error("security-headers.conf : une ligne add_header n'a pas le format attendu");
}
const securityHeaders = Object.fromEntries(headerLines.map((m) => [m[1], m[2].replace(/\\"/g, '"')]));
const apiProxy = { "/api": { target: "http://127.0.0.1:8000", ws: true, rewrite: (p: string) => p.replace(/^\/api/, "") } };

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  // /api est relayé vers FastAPI, comme nginx le fait en production.
  // allowedHosts : partage du serveur de dev par les tunnels VS Code (port transféré).
  server: { proxy: apiProxy, allowedHosts: [".devtunnels.ms"] },
  preview: { port: 4173, strictPort: true, proxy: apiProxy, headers: securityHeaders },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
