/// <reference lib="dom" />
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// Étape 1 : chaque maquette et chacun de ses états, à 360 et 1280 px, en clair et en sombre.
// Vérifie l'affichage, l'absence d'erreur console et de débordement horizontal, puis l'audit axe (WCAG 2 A et AA).
const SHOTS = "../docs/preuves/captures/etape-1";

const etats: Record<string, string> = {
  accueil: "maquette=accueil",
  connexion: "maquette=connexion",
  "connexion-erreur": "maquette=connexion&etat=erreur",
  "activation-1": "maquette=connexion&vue=activation&etape=1",
  "activation-2": "maquette=connexion&vue=activation&etape=2",
  "activation-3": "maquette=connexion&vue=activation&etape=3",
  "cc-unique": "maquette=cc",
  "cc-multiple": "maquette=cc&q=multiple",
  "cc-redigee": "maquette=cc&q=redigee",
  "cc-hors-ligne": "maquette=cc&etat=hors-ligne",
  "cc-remise": "maquette=cc&etat=remise",
  "cc-questions": "maquette=cc&etat=questions",
  resultat: "maquette=resultat",
  salle: "maquette=salle",
  "salle-main": "maquette=salle&etat=main",
  "salle-reactions": "maquette=salle&etat=reactions",
  "salle-verification": "maquette=salle&etat=verification",
  "salle-sondage": "maquette=salle&etat=sondage",
  "salle-video-hs": "maquette=salle&etat=video-hs",
  "salle-discussion": "maquette=salle&section=discussion",
  "salle-participants": "maquette=salle&section=participants",
  "salle-supports": "maquette=salle&section=supports",
  enseignant: "maquette=enseignant",
};

async function ouvrir(page: Page, query: string, erreurs: string[]) {
  page.on("console", (m) => m.type() === "error" && erreurs.push(m.text()));
  await page.goto(`/?${query}`);
  await expect(page.locator("h1").first()).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
}

for (const [nom, query] of Object.entries(etats)) {
  for (const scheme of ["light", "dark"] as const) {
    test(`${nom} (${scheme})`, async ({ page }) => {
      const erreurs: string[] = [];
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
      await ouvrir(page, query, erreurs);

      const deborde = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      expect(deborde, "pas de défilement horizontal").toBe(false);
      expect(erreurs, "aucune erreur console ni violation CSP").toEqual([]);

      const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      const resume = axe.violations.map((v) => `${v.id} (${v.nodes.length}) : ${v.nodes[0]?.target.join(" ")}`);
      expect(resume, "audit axe sans violation").toEqual([]);

      const largeur = page.viewportSize()?.width;
      await page.screenshot({ path: `${SHOTS}/${nom}-${largeur}-${scheme}.png`, fullPage: true });
    });
  }
}

test("CC : les touches A à D ne répondent que depuis les réponses, jamais derrière une fenêtre", async ({ page }) => {
  await ouvrir(page, "maquette=cc", []);
  const reponses: Record<string, string> = { A: "WHERE", B: "HAVING", C: "ORDER BY" };
  const choix = (lettre: string) => page.getByRole("radio", { name: reponses[lettre], exact: true });
  await expect(choix("B")).toBeChecked();

  await page.keyboard.press("c"); // focus hors des réponses : sans effet
  await expect(choix("B")).toBeChecked();

  await choix("B").focus();
  await page.keyboard.press("c");
  await expect(choix("C")).toBeChecked();

  // Ordinateur : « Remettre ma copie » ; téléphone : la feuille « Questions ». Les deux ouvrent un dialog.
  await page.getByRole("button", { name: /Remettre|^Questions$/ }).filter({ visible: true }).first().click();
  await expect(page.locator("dialog[open]")).toBeVisible();
  await page.keyboard.press("a"); // fenêtre ouverte : sans effet
  await expect(choix("C")).toBeChecked();
});

test("Salle : Échap ferme le menu des réactions", async ({ page }) => {
  await ouvrir(page, "maquette=salle", []);
  await page.getByRole("button", { name: "Réagir" }).click();
  const bravo = page.getByRole("button", { name: "Bravo" });
  await bravo.focus();
  await page.keyboard.press("Escape");
  await expect(bravo).toBeHidden();
});
