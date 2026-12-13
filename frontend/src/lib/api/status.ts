export type ApiStatus = "chargement" | "ok" | "injoignable";

export function statusLabel(s: ApiStatus): string {
  return {
    chargement: "Vérification du serveur…",
    ok: "Serveur joignable",
    injoignable: "Serveur injoignable : vérifiez votre connexion",
  }[s];
}
