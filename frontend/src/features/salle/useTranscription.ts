import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api/client";

// Web Speech API : pas encore typée par TypeScript, préfixée « webkit » dans Chrome.
type Resultat = { isFinal: boolean; 0: { transcript: string } };
type Reconnaissance = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: { resultIndex: number; results: ArrayLike<Resultat> }) => void) | null;
  onend: (() => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onstart: (() => void) | null;
  start: () => void;
  stop: () => void;
};
type Fenetre = { SpeechRecognition?: new () => Reconnaissance; webkitSpeechRecognition?: new () => Reconnaissance };
const Moteur = (window as Fenetre).SpeechRecognition ?? (window as Fenetre).webkitSpeechRecognition;

export const transcriptionPossible = Boolean(Moteur);
export type EtatTranscription = "arret" | "ecoute" | "refusee" | "erreur";

/** Dicte la voix de l'enseignant (fr-FR) et envoie chaque phrase finie au serveur. */
export function useTranscription(seanceId: number, actif: boolean) {
  const [etat, setEtat] = useState<EtatTranscription>("arret");
  const [envoyes, setEnvoyes] = useState(0);
  const voulu = useRef(actif);

  useEffect(() => {
    voulu.current = actif;
    if (!actif || !Moteur) return;
    const r = new Moteur();
    r.lang = "fr-FR";
    r.continuous = true;
    r.interimResults = false;
    let depuis = Date.now();
    r.onresult = (e) => {
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const res = e.results[i];
        if (!res.isFinal) continue;
        const texte = res[0].transcript.trim();
        const duree_s = Math.min(300, (Date.now() - depuis) / 1000);
        depuis = Date.now();
        if (!texte) continue;
        // Un segment perdu (réseau coupé) n'est pas renvoyé : la transcription reste approximative.
        api
          .POST("/seances/{seance_id}/transcription", { params: { path: { seance_id: seanceId } }, body: { texte: texte.slice(0, 2000), duree_s } })
          .then(({ data }) => data && setEnvoyes((n) => n + 1))
          .catch(() => undefined);
      }
    };
    r.onerror = (e) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") {
        voulu.current = false;
        setEtat("refusee");
      } else if (e.error !== "no-speech" && e.error !== "aborted") setEtat("erreur");
    };
    // Chrome coupe l'écoute après un silence : on la relance tant que l'enseignant la veut.
    r.onend = () => {
      if (!voulu.current) return;
      depuis = Date.now();
      try {
        r.start();
      } catch {
        setEtat("erreur");
      }
    };
    r.onstart = () => setEtat("ecoute");
    try {
      r.start();
    } catch {
      setTimeout(() => setEtat("erreur"));
    }
    return () => {
      voulu.current = false;
      r.onend = null;
      r.stop();
    };
  }, [seanceId, actif]);

  return { etat: actif ? etat : ("arret" as const), envoyes };
}
