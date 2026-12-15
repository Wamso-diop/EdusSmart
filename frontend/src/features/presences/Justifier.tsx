import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { Camera, WarningCircle } from "@phosphor-icons/react";
import { heure, jourDe, nomDuJour } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type Ligne = components["schemas"]["MaPresence"];
type Justificatif = components["schemas"]["JustificatifPublic"];

const TYPES = ["image/jpeg", "image/png", "image/webp"];
const TAILLE_MAX = 5 * 1024 * 1024; // même limite que le serveur, qui revérifie tout

/** L'étudiant dépose la photo d'un justificatif pour une absence ou un retard (SPEC F5). */
export function Justifier({ ligne, onFermer, onFait }: { ligne: Ligne; onFermer: () => void; onFait: (j: Justificatif) => void }) {
  const boite = useRef<HTMLDialogElement>(null);
  const id = useId();
  const [fichier, setFichier] = useState<File | null>(null);
  const [motif, setMotif] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  useEffect(() => {
    boite.current?.showModal();
  }, []);

  const soumettre = async (e: FormEvent) => {
    e.preventDefault();
    setErreur(null);
    if (!fichier) return setErreur("Choisissez la photo du justificatif.");
    if (!TYPES.includes(fichier.type)) return setErreur("Déposez une photo JPEG, PNG ou WebP.");
    if (fichier.size > TAILLE_MAX) return setErreur("La photo dépasse 5 Mo. Reprenez-la en qualité normale.");
    setEnvoi(true);
    try {
      const { data, error } = await api.POST("/justificatifs", {
        body: { seance_id: ligne.seance_id, fichier: fichier as unknown as string, motif },
        bodySerializer: () => {
          const donnees = new FormData();
          donnees.append("seance_id", String(ligne.seance_id));
          donnees.append("fichier", fichier);
          if (motif.trim()) donnees.append("motif", motif.trim());
          return donnees;
        },
      });
      if (!data) return setErreur(messageErreur(error));
      onFait(data);
    } catch {
      setErreur("Pas de connexion internet. Réessayez quand le réseau revient.");
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <dialog ref={boite} className="e-dialogue pr-feuille" aria-labelledby={`${id}-titre`} onClose={onFermer}>
      <form onSubmit={soumettre} noValidate>
        <h2 id={`${id}-titre`}>Justifier {ligne.statut === "en_retard" ? "un retard" : "une absence"}</h2>
        <p className="m-sec">
          {ligne.type} {ligne.ec_intitule}, {nomDuJour(jourDe(new Date(ligne.debut))).toLowerCase()} de {heure(ligne.debut)} à{" "}
          {heure(ligne.fin)}. La scolarité examine la photo ; si elle l'accepte, la séance passe en absence justifiée.
        </p>
        <label className="k-fichier k-depot">
          <Camera aria-hidden="true" />
          <span>{fichier ? fichier.name : "Choisir la photo du justificatif"}</span>
          <span className="k-depot__aide">JPEG, PNG ou WebP, 5 Mo au plus</span>
          <input type="file" accept={TYPES.join(",")} onChange={(e) => setFichier(e.target.files?.[0] ?? null)} />
        </label>
        <div className="pl-champ">
          <label htmlFor={`${id}-motif`}>Motif (facultatif)</label>
          <textarea
            id={`${id}-motif`}
            className="c-liste e-motif-champ"
            value={motif}
            maxLength={300}
            rows={2}
            onChange={(e) => setMotif(e.target.value)}
            placeholder="Certificat médical, convocation…"
          />
        </div>
        <div aria-live="assertive">
          {erreur && (
            <p className="k-message k-message--erreur" role="alert">
              <WarningCircle weight="fill" aria-hidden="true" />
              {erreur}
            </p>
          )}
        </div>
        <div className="e-dialogue__actions">
          <button type="button" className="m-btn m-btn--trait" onClick={() => boite.current?.close()}>
            Retour
          </button>
          <button type="submit" className="m-btn m-btn--encre" disabled={envoi}>
            {envoi ? "Envoi…" : "Envoyer"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
