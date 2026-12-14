import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { heure, jourDe, nomDuJour } from "./semaine";

type Seance = components["schemas"]["SeancePublique"];
export type Action = { seance: Seance; genre: "reporter" | "annuler" };

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
// « 08 h 00 » → « 08:00 » pour un champ horaire.
const versChamp = (iso: string) => heure(iso).replace(" h ", ":");

/** Reporter ou annuler une séance planifiée : motif obligatoire, inscrit au journal d'audit. */
export function ActionSeance({ action, onFermer, onFait }: { action: Action; onFermer: () => void; onFait: (texte: string) => void }) {
  const { seance: s, genre } = action;
  const boite = useRef<HTMLDialogElement>(null);
  const id = useId();
  const [date, setDate] = useState(jourDe(new Date(s.debut)));
  const [debut, setDebut] = useState(versChamp(s.debut));
  const [fin, setFin] = useState(versChamp(s.fin));
  const [motif, setMotif] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  useEffect(() => {
    boite.current?.showModal();
  }, []);

  const reporter = genre === "reporter";
  const soumettre = async (e: FormEvent) => {
    e.preventDefault();
    setErreur(null);
    if (motif.trim().length < 3) return setErreur("Indiquez le motif (3 caractères au moins) : il est communiqué à la classe.");
    if (reporter && fin <= debut) return setErreur("L'heure de fin doit suivre l'heure de début.");
    setEnvoi(true);
    try {
      const chemin = { path: { seance_id: s.id } };
      const { data, error } = reporter
        ? await api.POST("/seances/{seance_id}/reporter", {
            params: chemin,
            body: { debut: `${date}T${debut}:00+01:00`, fin: `${date}T${fin}:00+01:00`, motif: motif.trim() },
          })
        : await api.POST("/seances/{seance_id}/annuler", { params: chemin, body: { motif: motif.trim() } });
      if (!data) return setErreur(messageErreur(error));
      onFait(
        reporter
          ? `Séance reportée au ${nomDuJour(jourDe(new Date(data.debut))).toLowerCase()}, ${heure(data.debut)}.`
          : `Séance annulée : ${data.ec_intitule}.`,
      );
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <dialog ref={boite} className="e-dialogue" aria-labelledby={`${id}-titre`} onClose={onFermer}>
      <form onSubmit={soumettre} noValidate>
        <h2 id={`${id}-titre`}>{reporter ? "Reporter la séance" : "Annuler la séance"}</h2>
        <p className="m-sec">
          {s.type} {s.ec_intitule}, {nomDuJour(jourDe(new Date(s.debut))).toLowerCase()} de {heure(s.debut)} à {heure(s.fin)}.
        </p>
        {reporter && (
          <div className="pl-horaire">
            <Saisie label="Nouvelle date" type="date" value={date} onChange={setDate} />
            <Saisie label="Début" type="time" value={debut} onChange={setDebut} />
            <Saisie label="Fin" type="time" value={fin} onChange={setFin} />
          </div>
        )}
        <div className="pl-champ">
          <label htmlFor={`${id}-motif`}>Motif</label>
          <textarea
            id={`${id}-motif`}
            className="c-liste e-motif-champ"
            value={motif}
            maxLength={300}
            rows={3}
            onChange={(e) => setMotif(e.target.value)}
            placeholder={reporter ? "Salle indisponible, enseignant en mission…" : "Enseignant malade, jour férié…"}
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
          <button type="submit" className={reporter ? "m-btn m-btn--encre" : "m-btn m-btn--danger"} disabled={envoi}>
            {envoi ? "Envoi…" : reporter ? "Reporter" : "Annuler la séance"}
          </button>
        </div>
      </form>
    </dialog>
  );
}

function Saisie({ label, onChange, ...input }: { label: string; onChange: (v: string) => void } & Omit<React.InputHTMLAttributes<HTMLInputElement>, "onChange">) {
  const id = useId();
  return (
    <div className="pl-champ">
      <label htmlFor={id}>{label}</label>
      <input id={id} className="c-liste" {...input} onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}
