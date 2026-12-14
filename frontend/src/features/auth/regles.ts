import { z } from "zod";

// Règle validée par Boris (14/12/2026). Le serveur vérifie aussi les mots de passe courants et le matricule.
export const LONGUEUR_MIN = 10;

export const schemaMotDePasse = z
  .object({
    actuel: z.string().min(1, "Saisissez le mot de passe provisoire."),
    nouveau: z.string().min(LONGUEUR_MIN, `Au moins ${LONGUEUR_MIN} caractères.`).max(128, "Au plus 128 caractères."),
    confirmation: z.string(),
  })
  .refine((s) => s.nouveau === s.confirmation, {
    path: ["confirmation"],
    message: "Les deux mots de passe ne sont pas identiques.",
  })
  .refine((s) => s.nouveau !== s.actuel, {
    path: ["nouveau"],
    message: "Choisissez un mot de passe différent du provisoire.",
  });
