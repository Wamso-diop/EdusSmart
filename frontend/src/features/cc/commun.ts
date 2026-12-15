import { heure, jourDe, nomDuJour } from "@/features/seances/semaine";

export const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";

export const TYPES_QUESTION = {
  qcm_unique: "QCM, une réponse",
  qcm_multiple: "QCM, plusieurs réponses",
  vrai_faux: "Vrai ou faux",
  courte_texte: "Réponse courte (texte)",
  courte_nombre: "Réponse courte (nombre)",
  redigee: "Réponse rédigée",
} as const;

/** « Mardi 15 décembre à 08 h 00 », heure de Douala. */
export const quand = (iso: string) => `${nomDuJour(jourDe(new Date(iso)))} à ${heure(iso)}`;
