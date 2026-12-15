import { useEffect, useState } from "react";
import { CheckCircle, WarningCircle } from "@phosphor-icons/react";
import { heure, jourDe, nomDuJour } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import "@/features/inscriptions/demandes.css";
import "./justificatifs.css";

type Justificatif = components["schemas"]["JustificatifPublic"];
const HORS_LIGNE = "Pas de connexion internet. Rechargez la page quand le réseau revient.";

/** Scolarité : les justificatifs d'absence en attente, avec la photo, à accepter ou refuser (SPEC F5). */
export default function Justificatifs() {
  const [liste, setListe] = useState<Justificatif[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [annonce, setAnnonce] = useState<string | null>(null);

  useEffect(() => {
    api
      .GET("/justificatifs", { params: { query: { statut: "en_attente" } } })
      .then(({ data, error }) => (data ? setListe(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, []);

  const retirer = (j: Justificatif, texte: string) => {
    setListe((l) => l?.filter((x) => x.id !== j.id) ?? null);
    setAnnonce(texte);
  };

  return (
    <Coquille actif="Justificatifs" role="gestion">
      <div className="m-salut">
        <h1>Justificatifs d'absence</h1>
        <p>Une fois accepté, un justificatif fait passer la séance de l'étudiant en absence justifiée.</p>
      </div>
      <div aria-live="polite" className="k-annonce">
        {annonce && (
          <p className="k-message">
            <CheckCircle weight="fill" aria-hidden="true" />
            {annonce}
          </p>
        )}
      </div>
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {!liste && !erreur && <p className="m-sec">Chargement…</p>}
      {liste?.length === 0 && <p className="m-sec">Aucun justificatif en attente.</p>}
      <ul className="j-liste">
        {liste?.map((j) => (
          <Carte key={j.id} j={j} onDecision={retirer} />
        ))}
      </ul>
    </Coquille>
  );
}

function Carte({ j, onDecision }: { j: Justificatif; onDecision: (j: Justificatif, t: string) => void }) {
  const [photo, setPhoto] = useState<string | null>(null);
  const [photoKo, setPhotoKo] = useState(false);
  const [refus, setRefus] = useState(false);
  const [commentaire, setCommentaire] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [occupe, setOccupe] = useState(false);

  // la photo exige le jeton : on la télécharge puis on l'affiche depuis une URL locale
  useEffect(() => {
    let url: string | null = null;
    api
      .GET("/justificatifs/{j_id}/fichier", { params: { path: { j_id: j.id } }, parseAs: "blob" })
      .then(({ data }) => {
        if (data instanceof Blob) setPhoto((url = URL.createObjectURL(data)));
        else setPhotoKo(true);
      })
      .catch(() => setPhotoKo(true));
    return () => {
      if (url) URL.revokeObjectURL(url);
    };
  }, [j.id]);

  const qui = j.etudiant ?? "l'étudiant";
  const decider = async (accepte: boolean) => {
    if (!accepte && commentaire.trim().length < 3) return setErreur("Indiquez le motif du refus : l'étudiant le lira.");
    setOccupe(true);
    setErreur(null);
    try {
      const { data, error } = await api.POST("/justificatifs/{j_id}/decider", {
        params: { path: { j_id: j.id } },
        body: { accepte, commentaire: commentaire.trim() || null },
      });
      if (data) onDecision(j, accepte ? `Justificatif de ${qui} accepté.` : `Justificatif de ${qui} refusé.`);
      else setErreur(messageErreur(error));
    } catch {
      setErreur("Pas de connexion internet. Réessayez.");
    } finally {
      setOccupe(false);
    }
  };

  const idMotif = `motif-${j.id}`;
  return (
    <li className="j-carte">
      <div className="j-photo">
        {photo ? (
          <a href={photo} target="_blank" rel="noreferrer">
            <img src={photo} alt={`Justificatif de ${qui}`} />
          </a>
        ) : (
          <p className="m-sec">{photoKo ? "Photo indisponible. Rechargez la page." : "Chargement de la photo…"}</p>
        )}
      </div>
      <div className="j-texte">
        <p className="d-qui">{qui}</p>
        <p className="m-sec">
          {j.ec_intitule} ({j.ec_code}), {nomDuJour(jourDe(new Date(j.debut))).toLowerCase()} à {heure(j.debut)}
        </p>
        {j.motif && <p className="j-motif">« {j.motif} »</p>}
        {refus ? (
          <div className="d-refus">
            <label htmlFor={idMotif}>Motif du refus, lu par l'étudiant</label>
            <textarea id={idMotif} value={commentaire} onChange={(e) => setCommentaire(e.target.value)} rows={2} maxLength={300}
              aria-invalid={erreur ? true : undefined} aria-describedby={erreur ? `${idMotif}-e` : undefined} />
            <div className="d-actions">
              <button className="m-btn m-btn--trait" onClick={() => setRefus(false)} disabled={occupe}>Annuler</button>
              <button className="m-btn m-btn--danger" onClick={() => decider(false)} disabled={occupe}>Refuser</button>
            </div>
          </div>
        ) : (
          <div className="d-actions">
            <button className="m-btn m-btn--trait" onClick={() => setRefus(true)} disabled={occupe}
              aria-label={`Refuser le justificatif de ${qui}`}>Refuser</button>
            <button className="m-btn m-btn--encre" onClick={() => decider(true)} disabled={occupe}
              aria-label={`Accepter le justificatif de ${qui}`}>Accepter</button>
          </div>
        )}
        {erreur && (
        <p className="k-message k-message--erreur" id={`${idMotif}-e`} role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      </div>
    </li>
  );
}
