import { expect, test } from "@playwright/test";

const SHOTS = "../docs/preuves/captures/etape-0";

for (const scheme of ["light", "dark"] as const) {
  test(`la page s'affiche et joint l'API (${scheme})`, async ({ page }, info) => {
    const errors: string[] = [];
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    await page.emulateMedia({ colorScheme: scheme });
    await page.goto("/statut");
    await expect(page.getByRole("heading", { name: "EduSmart ENSPD" })).toBeVisible();
    await expect(page.getByRole("status")).toHaveText("Serveur joignable");
    expect(errors, "aucune violation CSP ni erreur console").toEqual([]);
    await page.screenshot({ path: `${SHOTS}/accueil-${info.project.name}-${scheme}.png` });
  });
}

test("API coupée : message clair, pas d'écran blanc", async ({ page }) => {
  await page.route("**/api/health", (r) => r.abort("internetdisconnected"));
  await page.goto("/statut");
  await expect(page.getByRole("status")).toHaveText(/Serveur injoignable/);
});

// Les en-têtes de l'API seule sont prouvés par pytest (tests/test_security.py).
test("en-têtes de sécurité sur le frontend et l'API", async ({ request }) => {
  for (const path of ["/", "/api/health"]) {
    const h = (await request.get(path)).headers();
    expect(h["content-security-policy"], path).toContain("frame-src https://8x8.vc");
    expect(h["content-security-policy"], path).not.toContain("unsafe-inline");
    expect(h["x-content-type-options"], path).toBe("nosniff");
    expect(h["strict-transport-security"], path).toContain("max-age=31536000");
    expect(h["referrer-policy"], path).toBe("strict-origin-when-cross-origin");
  }
});

test("/api/ready répond via le relais /api", async ({ request }) => {
  const r = await request.get("/api/ready");
  expect(r.status()).toBe(200);
  expect((await r.json()).base).toBe(true);
});
