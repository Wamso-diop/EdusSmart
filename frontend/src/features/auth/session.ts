import { create } from "zustand";
import type { components } from "@/lib/api/schema";

export type Utilisateur = components["schemas"]["UtilisateurPublic"];
export type SessionOuverte = components["schemas"]["SessionOuverte"];

type Etat = {
  // Jeton d'accès en mémoire seulement (jamais localStorage) : la session survit au
  // rechargement grâce au cookie httpOnly de rafraîchissement.
  jeton: string | null;
  utilisateur: Utilisateur | null;
  pret: boolean; // vrai dès que l'on sait si une session existe
};

export const useSession = create<Etat>(() => ({ jeton: null, utilisateur: null, pret: false }));

export function ouvrir(s: SessionOuverte) {
  useSession.setState({ jeton: s.jeton_acces, utilisateur: s.utilisateur, pret: true });
}

export function fermer() {
  useSession.setState({ jeton: null, utilisateur: null, pret: true });
}

let enCours: Promise<boolean> | null = null;

/** Échange le cookie de session contre un jeton d'accès neuf (une seule requête à la fois). */
export function rafraichir(): Promise<boolean> {
  enCours ??= fetch("/api/auth/rafraichir", { method: "POST" })
    .then(async (r) => {
      if (r.ok) {
        ouvrir(await r.json());
        return true;
      }
      // Seule une 401 dit que la session est finie ; un 5xx passager ne déconnecte personne.
      if (r.status === 401) fermer();
      else useSession.setState({ pret: true });
      return false;
    })
    .catch(() => {
      // Réseau coupé : on ne sait pas, on laisse l'écran de connexion l'expliquer.
      useSession.setState({ pret: true });
      return false;
    })
    .finally(() => {
      enCours = null;
    });
  return enCours;
}

export async function deconnecter() {
  await fetch("/api/auth/deconnexion", { method: "POST" }).catch(() => undefined);
  fermer();
}

/** Rôle qui décide de l'accueil, quand un compte en a plusieurs. */
export function rolePrincipal(u: Utilisateur): string {
  const ordre = ["admin", "scolarite", "chef_departement", "resp_filiere", "enseignant", "delegue", "etudiant"];
  return ordre.find((r) => u.roles.includes(r)) ?? "etudiant";
}
