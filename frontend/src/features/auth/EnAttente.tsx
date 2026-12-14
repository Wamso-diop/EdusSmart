import { useState } from "react";
import { Hourglass, XCircle } from "@phosphor-icons/react";
import { CadreAcces } from "./CadreAcces";
import { deconnecter, rafraichir, useSession } from "./session";

/** Compte inscrit mais pas encore validé (ou refusé) : aucun cours, seulement l'état de la demande. */
export default function EnAttente() {
  const u = useSession((s) => s.utilisateur)!;
  const [verification, setVerification] = useState(false);
  const refuse = u.inscription_statut === "refuse";

  const actualiser = async () => {
    setVerification(true);
    await rafraichir(); // relit le profil : la page change si la demande a été traitée
    setVerification(false);
  };

  return (
    <CadreAcces
      aide={
        <button type="button" className="c-lien" onClick={() => deconnecter().then(() => window.location.assign("/connexion"))}>
          Se déconnecter
        </button>
      }
    >
      <div className="c-champs" role="status">
        {refuse ? (
          <XCircle className="c-etat-ico c-etat-ico--refus" weight="fill" aria-hidden="true" />
        ) : (
          <Hourglass className="c-etat-ico" aria-hidden="true" />
        )}
        <h1>{refuse ? "Inscription refusée" : "Inscription en attente"}</h1>
        {refuse ? (
          <>
            <p className="c-intro">Le responsable de votre filière a refusé votre inscription, pour ce motif :</p>
            <p className="c-note">{u.motif_refus}</p>
            <p className="c-intro">Adressez-vous à la scolarité ou au responsable de votre filière.</p>
          </>
        ) : (
          <>
            <p className="c-intro">
              Bonjour {u.prenom}. Votre compte est créé. Le responsable de votre filière doit valider votre inscription
              avant que vous puissiez suivre les cours.
            </p>
            <button className="m-btn m-btn--encre" type="button" onClick={actualiser} disabled={verification}>
              {verification ? "Vérification…" : "Vérifier à nouveau"}
            </button>
          </>
        )}
      </div>
    </CadreAcces>
  );
}
