import { useEffect, useState } from "react";
import { CheckCircle, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import "@/features/comptes/comptes.css";
import "./demandes.css";

type Demande = components["schemas"]["Demande"];

/** Demandes d'inscription des filières du responsable : valider, ou refuser avec un motif. */
export function Demandes() {
  const [demandes, setDemandes] = useState<Demande[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [annonce, setAnnonce] = useState<string | null>(null);

  useEffect(() => {
    api
      .GET("/inscriptions", { params: { query: { statut: "en_attente" } } })
      .then(({ data, error }) => (data ? setDemandes(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur("Pas de connexion internet. Rechargez la page quand le réseau revient."));
  }, []);

  const retirer = (d: Demande, texte: string) => {
    setDemandes((liste) => liste?.filter((x) => x.id !== d.id) ?? null);
    setAnnonce(texte);
  };

  return (
    <section className="m-carte d-demandes" aria-labelledby="demandes-titre">
      <h2 id="demandes-titre">Inscriptions à valider</h2>
      <div aria-live="polite">
        {annonce && (
          <p className="k-message">
            <CheckCircle weight="fill" aria-hidden="true" />
            {annonce}
          </p>
        )}
        {erreur && (
          <p className="k-message k-message--erreur" role="alert">
            <WarningCircle weight="fill" aria-hidden="true" />
            {erreur}
          </p>
        )}
      </div>
      {demandes?.length === 0 && <p className="m-sec">Aucune demande en attente.</p>}
      <ul className="d-liste">
        {demandes?.map((d) => (
          <LigneDemande key={d.id} demande={d} onDecision={retirer} />
        ))}
      </ul>
    </section>
  );
}

function LigneDemande({ demande: d, onDecision }: { demande: Demande; onDecision: (d: Demande, t: string) => void }) {
  const [refus, setRefus] = useState(false);
  const [motif, setMotif] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [occupe, setOccupe] = useState(false);
  const qui = `${d.prenom} ${d.nom}`;

  const decider = async (valider: boolean) => {
    if (!valider && motif.trim().length < 3) return setErreur("Indiquez le motif du refus.");
    setOccupe(true);
    setErreur(null);
    try {
      const chemin = { params: { path: { utilisateur_id: d.id } } };
      const { data, error } = valider
        ? await api.POST("/inscriptions/{utilisateur_id}/valider", chemin)
        : await api.POST("/inscriptions/{utilisateur_id}/refuser", { ...chemin, body: { motif } });
      if (data) onDecision(d, valider ? `Inscription de ${qui} validée.` : `Inscription de ${qui} refusée.`);
      else setErreur(messageErreur(error));
    } catch {
      setErreur("Pas de connexion internet. Réessayez.");
    } finally {
      setOccupe(false);
    }
  };

  const idMotif = `motif-${d.id}`;
  return (
    <li>
      <div>
        <p className="d-qui">{qui}</p>
        <p className="m-sec">
          {d.matricule}, {d.filiere}, niveau {d.niveau}
          {d.email && <>, {d.email}</>}
        </p>
      </div>
      {refus ? (
        <div className="d-refus">
          <label htmlFor={idMotif}>Motif du refus, lu par l'étudiant</label>
          <textarea id={idMotif} value={motif} onChange={(e) => setMotif(e.target.value)} rows={2} maxLength={500}
            aria-invalid={erreur ? true : undefined} aria-describedby={erreur ? `${idMotif}-e` : undefined} />
          <div className="d-actions">
            <button className="m-btn m-btn--trait" onClick={() => setRefus(false)} disabled={occupe}>Annuler</button>
            <button className="m-btn m-btn--danger" onClick={() => decider(false)} disabled={occupe}>Refuser</button>
          </div>
        </div>
      ) : (
        <div className="d-actions">
          <button className="m-btn m-btn--trait" onClick={() => setRefus(true)} disabled={occupe}
            aria-label={`Refuser l'inscription de ${qui}`}>Refuser</button>
          <button className="m-btn m-btn--encre" onClick={() => decider(true)} disabled={occupe}
            aria-label={`Valider l'inscription de ${qui}`}>Valider</button>
        </div>
      )}
      {erreur && (
        <p className="k-message k-message--erreur d-erreur" id={`${idMotif}-e`} role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
    </li>
  );
}
