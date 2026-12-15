import { useEffect, useRef, useState } from "react";
import { rafraichir, useSession } from "@/features/auth/session";

/** État de la liaison de présence, montré à l'étudiant pour qu'il sache si son temps compte. */
export type Liaison = "connexion" | "active" | "coupee" | "fin" | "refus";
export type Verification = { id: number; expire: number };
export type Niveau = "clair" | "moitie" | "perdu";

const INTERVALLE = 30_000;
const RECONNEXION = 5_000;

// Même origine par défaut (/api relayé par nginx ou Vite). Sur Vercel, qui ne relaie pas les
// WebSockets, VITE_WS_URL donne l'adresse directe du backend (ex. wss://edusmart-api.onrender.com).
const adresseWs = () =>
  import.meta.env.VITE_WS_URL || `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/api`;

/** Ouvre le WebSocket de la séance : authentification, signal toutes les 30 s (avec la visibilité
 * de l'onglet, Page Visibility API), « Je suis là » à confirmer. Se reconnecte après une coupure. */
export function usePresence(seanceId: number, actif: boolean) {
  const [liaison, setLiaison] = useState<Liaison>("connexion");
  const [verification, setVerification] = useState<Verification | null>(null);
  const socket = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!actif) return;
    let arrete = false;
    let demonte = false; // page quittée : plus aucune reconnexion
    let minuterie: ReturnType<typeof setInterval> | undefined;
    let relance: ReturnType<typeof setTimeout> | undefined;
    const signal = () =>
      socket.current?.readyState === WebSocket.OPEN &&
      socket.current.send(JSON.stringify({ type: "signal", visible: document.visibilityState === "visible" }));

    const ouvrir = (dejaRafraichi = false) => {
      const ws = new WebSocket(`${adresseWs()}/ws/seances/${seanceId}`);
      socket.current = ws;
      ws.onopen = () => ws.send(JSON.stringify({ type: "auth", jeton: useSession.getState().jeton }));
      ws.onmessage = (e) => {
        const m = JSON.parse(e.data);
        if (m.type === "bienvenue") {
          setLiaison("active");
          signal();
          clearInterval(minuterie);
          minuterie = setInterval(signal, INTERVALLE);
        } else if (m.type === "recu") setLiaison("active");
        else if (m.type === "je_suis_la") setVerification({ id: m.id, expire: Date.now() + m.delai * 1000 });
        else if (m.type === "fin") {
          arrete = true;
          setLiaison("fin");
        } else if (m.type === "erreur") {
          if (m.code === "non_authentifie" && !dejaRafraichi) {
            // Jeton expiré (15 min) : on en reprend un et on réessaie une fois.
            arrete = true;
            void rafraichir().then((ok) => {
              if (demonte) return;
              arrete = !ok;
              if (ok) ouvrir(true);
              else setLiaison("refus");
            });
          } else {
            arrete = true;
            setLiaison(m.code === "seance_fermee" ? "fin" : "refus");
          }
        }
      };
      ws.onclose = () => {
        clearInterval(minuterie);
        if (arrete || socket.current !== ws) return;
        setLiaison("coupee");
        relance = setTimeout(() => ouvrir(), RECONNEXION);
      };
    };
    ouvrir();
    // Un retour sur l'onglet est signalé tout de suite (le serveur ignore les rafales).
    const visibilite = () => document.visibilityState === "visible" && signal();
    document.addEventListener("visibilitychange", visibilite);
    return () => {
      arrete = demonte = true;
      clearInterval(minuterie);
      clearTimeout(relance);
      document.removeEventListener("visibilitychange", visibilite);
      socket.current?.close();
      socket.current = null;
    };
  }, [seanceId, actif]);

  const confirmer = () => {
    if (verification && socket.current?.readyState === WebSocket.OPEN) {
      socket.current.send(JSON.stringify({ type: "present", id: verification.id }));
    }
    setVerification(null);
  };
  // thermomètre : si la liaison est coupée, l'avis est perdu (il ne vaut que pour l'instant présent)
  const dire = (niveau: Niveau) => socket.current?.readyState === WebSocket.OPEN && socket.current.send(JSON.stringify({ type: "comprehension", niveau }));
  return { liaison, verification, confirmer, dire };
}
