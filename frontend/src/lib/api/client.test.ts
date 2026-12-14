import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Faux serveur : /api/auth/rafraichir répond selon `rafraichissementOk`, les autres routes
// répondent 401 tant que le jeton n'est pas « neuf ».
let rafraichissementOk = true;
const appels: { url: string; auth: string | null }[] = [];

const fauxFetch = vi.fn(async (entree: RequestInfo | URL, init?: RequestInit) => {
  const req = entree instanceof RequestNode ? entree : new RequestNavigateur(String(entree), init);
  const url = new URL(req.url).pathname;
  appels.push({ url, auth: req.headers.get("authorization") });
  if (url === "/api/auth/rafraichir") {
    if (!rafraichissementOk) return new Response("{}", { status: 401 });
    return Response.json({
      jeton_acces: "neuf",
      expire_dans: 900,
      utilisateur: { id: 1, matricule: "X", email: null, nom: "N", prenom: "P", roles: ["scolarite"], doit_changer_mdp: false },
    });
  }
  if (req.headers.get("authorization") !== "Bearer neuf") return new Response("{}", { status: 401 });
  return Response.json({ ok: true });
});

// Le navigateur résout « /api/… » par rapport à la page ; Node exige une URL absolue.
const RequestNode = globalThis.Request;
class RequestNavigateur extends RequestNode {
  constructor(entree: RequestInfo | URL, init?: RequestInit) {
    super(typeof entree === "string" && entree.startsWith("/") ? `http://localhost${entree}` : entree, init);
  }
}

async function charger() {
  vi.stubGlobal("Request", RequestNavigateur);
  vi.stubGlobal("fetch", fauxFetch); // openapi-fetch capture fetch à la création du client
  vi.resetModules();
  const client = await import("./client");
  const session = await import("@/features/auth/session");
  session.useSession.setState({ jeton: "perime", utilisateur: null, pret: true });
  return { ...client, ...session };
}

beforeEach(() => {
  appels.length = 0;
  rafraichissementOk = true;
});
afterEach(() => vi.unstubAllGlobals());

describe("client API : jeton et rafraîchissement", () => {
  it("joint le jeton, rafraîchit la session sur une 401 et rejoue la requête une fois", async () => {
    const { api, useSession } = await charger();
    const { response } = await api.POST("/comptes/reinitialiser", { body: { identifiant: "X" } });
    expect(response.status).toBe(200);
    expect(appels.map((a) => `${a.url} ${a.auth}`)).toEqual([
      "/api/comptes/reinitialiser Bearer perime",
      "/api/auth/rafraichir null",
      "/api/comptes/reinitialiser Bearer neuf",
    ]);
    expect(useSession.getState().jeton).toBe("neuf");
  });

  it("session expirée : renvoie la 401 et ferme la session", async () => {
    rafraichissementOk = false;
    const { api, useSession } = await charger();
    const { response } = await api.POST("/comptes/reinitialiser", { body: { identifiant: "X" } });
    expect(response.status).toBe(401);
    expect(useSession.getState().utilisateur).toBeNull();
    expect(useSession.getState().jeton).toBeNull();
  });

  it("ne rejoue jamais une route /auth (un mauvais mot de passe reste une 401)", async () => {
    const { api } = await charger();
    const { response } = await api.POST("/auth/connexion", { body: { identifiant: "x", mot_de_passe: "y" } });
    expect(response.status).toBe(401);
    expect(appels.map((a) => a.url)).toEqual(["/api/auth/connexion"]);
  });

  it("une seule requête de rafraîchissement pour plusieurs 401 simultanées", async () => {
    const { api } = await charger();
    await Promise.all([1, 2, 3].map(() => api.POST("/comptes/reinitialiser", { body: { identifiant: "X" } })));
    expect(appels.filter((a) => a.url === "/api/auth/rafraichir")).toHaveLength(1);
  });
});
