import createClient from "openapi-fetch";
import { rafraichir, useSession } from "@/features/auth/session";
import type { paths } from "./schema";

// Toujours la même origine : /api est relayé vers FastAPI (proxy Vite en dev, nginx en prod).
export const api = createClient<paths>({ baseUrl: "/api" });

// Copie de chaque requête, pour la rejouer une fois après un rafraîchissement de session.
const copies = new Map<string, Request>();

api.use({
  onRequest({ request, id }) {
    const jeton = useSession.getState().jeton;
    if (jeton) request.headers.set("Authorization", `Bearer ${jeton}`);
    copies.set(id, request.clone());
    return request;
  },
  async onResponse({ response, id }) {
    const copie = copies.get(id);
    copies.delete(id);
    // Connexion et rafraîchissement gèrent eux-mêmes leurs 401 (mauvais mot de passe, session finie).
    const chemin = copie && new URL(copie.url).pathname;
    if (response.status !== 401 || !copie || chemin === "/api/auth/connexion" || chemin === "/api/auth/rafraichir") {
      return response;
    }
    if (!(await rafraichir())) return response;
    copie.headers.set("Authorization", `Bearer ${useSession.getState().jeton}`);
    return fetch(copie);
  },
  onError({ id }) {
    copies.delete(id);
  },
});

/** Message d'erreur présentable, quel que soit le format renvoyé par l'API. */
export function messageErreur(erreur: unknown, defaut = "Une erreur est survenue. Réessayez."): string {
  const detail = (erreur as { detail?: unknown } | undefined)?.detail;
  if (detail && typeof detail === "object" && "message" in detail) return String(detail.message);
  return defaut;
}
