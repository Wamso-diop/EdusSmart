/// <reference lib="dom" />
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { COMPTES, MDP_DEMO } from "./comptes";

// Étape 2 : connexion de chaque rôle, garde des routes, premier mot de passe, comptes (import et
// réinitialisation). Captures 360/1280 en clair et sombre, audit axe sur chaque écran.
const SHOTS = "../docs/preuves/captures/etape-2";
const MESSAGE_REFUS =
  "Matricule, e-mail ou mot de passe incorrect. Après plusieurs essais, la connexion est bloquée 15 minutes.";

async function seConnecter(page: Page, identifiant: string, mdp = MDP_DEMO) {
  await page.goto("/connexion");
  await page.getByLabel("Matricule ou e-mail").fill(identifiant);
  await page.getByLabel("Mot de passe", { exact: true }).fill(mdp);
  await page.getByRole("button", { name: "Se connecter" }).click();
}

async function seDeconnecter(page: Page) {
  await page.getByRole("button", { name: "Se déconnecter" }).filter({ visible: true }).click();
  await expect(page.getByRole("heading", { name: "Connexion" })).toBeVisible(); // rechargement terminé
}

async function verifierEtCapturer(page: Page, nom: string) {
  await page.evaluate(() => document.fonts.ready);
  const deborde = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(deborde, "pas de défilement horizontal").toBe(false);
  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  expect(axe.violations.map((v) => `${v.id} : ${v.nodes[0]?.target.join(" ")}`)).toEqual([]);
  for (const scheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
    await page.screenshot({ path: `${SHOTS}/${nom}-${page.viewportSize()?.width}-${scheme}.png`, fullPage: true });
  }
  await page.emulateMedia({ colorScheme: "light" });
}

let erreurs: string[] = [];
test.beforeEach(({ page }) => {
  erreurs = [];
  page.on("console", (m) => {
    // Les refus attendus (401, 403, 422, 423) sont journalisés par le navigateur : ce ne sont pas des bogues.
    if (m.type() === "error" && !/status of 4\d\d|ERR_INTERNET_DISCONNECTED/.test(m.text())) erreurs.push(m.text());
  });
});
test.afterEach(() => expect(erreurs, "aucune erreur console ni violation CSP").toEqual([]));

for (const { role, identifiant, titre } of COMPTES) {
  test(`${role} : connexion, accueil de son rôle, session gardée au rechargement, déconnexion`, async ({ page }) => {
    await seConnecter(page, identifiant);
    await expect(page).toHaveURL("/");
    await expect(page.getByRole("heading", { level: 1, name: titre })).toBeVisible();

    await page.reload(); // le jeton d'accès est en mémoire : la session revient par le cookie httpOnly
    await expect(page.getByRole("heading", { level: 1, name: titre })).toBeVisible();
    expect(await page.evaluate(() => JSON.stringify(localStorage) + document.cookie)).not.toContain("ey");

    await seDeconnecter(page);
    await page.goto("/");
    await expect(page).toHaveURL("/connexion");
  });
}

test("une route protégée refuse un mauvais rôle (API)", async ({ request }) => {
  const r = await request.post("/api/auth/connexion", { data: { identifiant: "DEMO-ETU", mot_de_passe: MDP_DEMO } });
  const { jeton_acces } = await r.json();
  const refus = await request.post("/api/comptes/reinitialiser", {
    data: { identifiant: "DEMO-DEL" },
    headers: { Authorization: `Bearer ${jeton_acces}` },
  });
  expect(refus.status()).toBe(403);
  expect((await refus.json()).detail.code).toBe("acces_refuse");
  expect((await request.get("/api/auth/moi")).status()).toBe(401);
});

test("connexion : erreurs claires (champs vides, mauvais mot de passe, réseau coupé, oubli)", async ({ page }) => {
  await page.goto("/connexion");
  await page.getByRole("button", { name: "Se connecter" }).click();
  await expect(page.getByText("Saisissez votre matricule ou votre e-mail.")).toBeVisible();
  await expect(page.getByText("Saisissez votre mot de passe.")).toBeVisible();

  await page.getByRole("button", { name: "Mot de passe oublié ?" }).click();
  await expect(page.getByText(/Adressez-vous à la scolarité/)).toBeVisible();

  await seConnecter(page, "DEMO-ETU", "pas-le-bon-mot-de-passe");
  await expect(page.getByRole("alert")).toHaveText(MESSAGE_REFUS);
  await verifierEtCapturer(page, "connexion-erreur");

  await page.route("**/api/auth/connexion", (r) => r.abort("internetdisconnected"));
  await page.getByRole("button", { name: "Se connecter" }).click();
  await expect(page.getByRole("alert")).toHaveText(/Pas de connexion internet/);
});

test("captures : connexion, premier mot de passe, comptes avec anomalies, accueil responsable", async ({ page }) => {
  await page.goto("/connexion");
  await expect(page.getByRole("heading", { name: "Connexion" })).toBeVisible();
  await verifierEtCapturer(page, "connexion");

  // Premier mot de passe : session simulée d'un compte au mot de passe provisoire.
  await page.route("**/api/auth/rafraichir", (r) =>
    r.fulfill({
      json: {
        jeton_acces: "simule",
        expire_dans: 900,
        utilisateur: {
          id: 1, matricule: "19G00123", email: null, nom: "Ndjock", prenom: "Aïcha",
          roles: ["etudiant"], doit_changer_mdp: true,
        },
      },
    }),
  );
  await page.goto("/");
  await expect(page).toHaveURL("/premier-mot-de-passe");
  await page.getByLabel("Nouveau mot de passe", { exact: true }).fill("court");
  await page.getByLabel("Confirmez le nouveau mot de passe").fill("autre");
  await page.getByRole("button", { name: "Enregistrer et continuer" }).click();
  await expect(page.getByText("Au moins 10 caractères.")).toBeVisible();
  await verifierEtCapturer(page, "premier-mot-de-passe");
  await page.unroute("**/api/auth/rafraichir");

  await page.context().clearCookies();
  await seConnecter(page, "scolarite@demo.edusmart");
  await expect(page.getByRole("heading", { level: 1, name: "Comptes" })).toBeVisible();
  await page.getByLabel("Choisir le fichier Excel").setInputFiles("e2e/fichiers/comptes-anomalies.xlsx");
  await page.getByRole("button", { name: "Vérifier le fichier" }).click();
  await expect(page.getByText("5 lignes sur 6 à corriger")).toBeVisible();
  for (const texte of ["Matricule manquant", "Adresse e-mail invalide", "Rôle inconnu : professeur",
    "Matricule en double (déjà ligne 2)", "Ce matricule a déjà un compte"]) {
    await expect(page.getByText(texte)).toBeVisible();
  }
  await verifierEtCapturer(page, "comptes-anomalies");

  await seDeconnecter(page);
  await seConnecter(page, "chef.departement@demo.edusmart");
  await expect(page.getByRole("heading", { level: 1, name: "Bonjour, Joseph" })).toBeVisible();
  await verifierEtCapturer(page, "accueil-chef-departement");
});

// Parcours qui créent ou modifient des comptes : une seule fois (ordinateur), dans l'ordre.
test.describe.serial("parcours complet d'un nouvel étudiant", () => {
  test.skip(({ viewport }) => (viewport?.width ?? 0) < 1024, "exécuté une fois, sur ordinateur");

  test("la scolarité importe deux comptes et reçoit la fiche", async ({ page }) => {
    await seConnecter(page, "scolarite@demo.edusmart");
    await expect(page.getByRole("heading", { level: 1, name: "Comptes" })).toBeVisible();
    await page.getByLabel("Choisir le fichier Excel").setInputFiles("e2e/fichiers/comptes-nouveaux.xlsx");
    await page.getByRole("button", { name: "Vérifier le fichier" }).click();
    await expect(page.getByText("2 comptes prêts à être créés")).toBeVisible();
    const telechargement = page.waitForEvent("download");
    await page.getByRole("button", { name: "Créer les 2 comptes" }).click();
    expect((await telechargement).suggestedFilename()).toMatch(/^comptes-\d{8}-\d{4}\.xlsx$/);
    await expect(page.getByText("2 comptes créés")).toBeVisible();
    await verifierEtCapturer(page, "comptes-crees");
  });

  test("mot de passe oublié, premier login, mot de passe choisi, accueil", async ({ page }) => {
    await seConnecter(page, "scolarite@demo.edusmart");
    await expect(page.getByRole("heading", { level: 1, name: "Comptes" })).toBeVisible();
    await page.getByLabel("Matricule ou e-mail").fill("E2E-0001");
    await page.getByRole("button", { name: "Réinitialiser" }).click();
    const provisoire = (await page.locator(".k-mdp").textContent())!.trim();
    expect(provisoire).toMatch(/^[a-zA-Z2-9]{10}$/);
    await verifierEtCapturer(page, "comptes-reinitialisation");
    await seDeconnecter(page);

    await seConnecter(page, "E2E-0001", provisoire);
    await expect(page).toHaveURL("/premier-mot-de-passe");
    await page.goto("/"); // la garde ramène au changement obligatoire
    await expect(page).toHaveURL("/premier-mot-de-passe");
    await page.getByLabel("Mot de passe provisoire").fill(provisoire);
    await page.getByLabel("Nouveau mot de passe", { exact: true }).fill("azertyuiop");
    await page.getByLabel("Confirmez le nouveau mot de passe").fill("azertyuiop");
    await page.getByRole("button", { name: "Enregistrer et continuer" }).click();
    await expect(page.getByRole("alert")).toContainText("trop courant");

    await page.getByLabel("Nouveau mot de passe", { exact: true }).fill("le marché central de Douala");
    await page.getByLabel("Confirmez le nouveau mot de passe").fill("le marché central de Douala");
    await page.getByRole("button", { name: "Enregistrer et continuer" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Bonjour, Mireille" })).toBeVisible();
  });

  test("cinq échecs bloquent cet appareil, avec une réponse qui ne révèle rien", async ({ page, request }) => {
    for (let i = 0; i < 5; i++) {
      await seConnecter(page, "E2E-0002", `mauvais-mot-${i}-xx`);
      await expect(page.getByRole("alert")).toHaveText(MESSAGE_REFUS);
    }
    // Même le bon mot de passe est refusé depuis cet appareil pendant 15 minutes.
    const r = await request.post("/api/auth/connexion", { data: { identifiant: "E2E-0002", mot_de_passe: MDP_DEMO } });
    expect(r.status()).toBe(401);
  });
});
