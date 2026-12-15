import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type Notification = components["schemas"]["Notification"];

// shortcut: « lu » est retenu dans ce navigateur seulement ; une table côté serveur si Boris veut le suivre d'un appareil à l'autre.
const cle = (utilisateurId: number) => `edusmart-notifs-lues-${utilisateurId}`;
const lues = (id: number): string[] => {
  try {
    return JSON.parse(localStorage.getItem(cle(id)) ?? "[]");
  } catch {
    return [];
  }
};

/** Notifications de l'utilisateur, relues chaque minute quand la page est visible. Un seul appel
 *  par écran : la coquille partage ce state entre la cloche du téléphone et celle de l'ordinateur. */
export function useNotifications(utilisateurId: number, actif = true) {
  const [liste, setListe] = useState<Notification[] | null>(null);
  const [vues, setVues] = useState<string[]>(() => lues(utilisateurId));

  const charger = useCallback(() => {
    api
      .GET("/notifications")
      .then(({ data }) => data && setListe(data))
      .catch(() => undefined); // hors connexion : on garde la dernière liste
  }, []);

  useEffect(() => {
    if (!actif) return; // maquettes, sans session
    charger();
    const minuteur = window.setInterval(() => {
      if (document.visibilityState === "visible") charger();
    }, 60_000);
    return () => window.clearInterval(minuteur);
  }, [charger, actif]);

  const marquer = (ids: string[]) => {
    // On ne garde que les identifiants encore présents : la liste ne grossit pas indéfiniment.
    const suivantes = [...new Set([...vues, ...ids])].filter((i) => liste?.some((n) => n.id === i));
    localStorage.setItem(cle(utilisateurId), JSON.stringify(suivantes));
    setVues(suivantes);
  };
  return { liste, vues, marquer, charger };
}

