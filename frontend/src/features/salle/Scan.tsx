import { useEffect, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { CheckCircle, WarningCircle } from "@phosphor-icons/react";
import { heure } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";

const HORS_LIGNE = "Pas de connexion internet. Rapprochez-vous d'un réseau puis scannez de nouveau.";

/** Ouverte par l'appareil photo en scannant le QR code de la salle : enregistre l'arrivée. */
export default function Scan() {
  const id = Number(useParams().id);
  const jeton = useSearchParams()[0].get("j") ?? "";
  const [arrivee, setArrivee] = useState<string | null>(null);
  const [erreurServeur, setErreur] = useState<string | null>(null);
  const erreur = jeton ? erreurServeur : "Ce lien ne contient pas de code. Scannez le QR code affiché en salle.";
  const envoye = useRef(false); // une seule fois, même si React rejoue l'effet

  useEffect(() => {
    if (envoye.current || !jeton) return;
    envoye.current = true;
    api
      .POST("/seances/{seance_id}/scan", { params: { path: { seance_id: id } }, body: { jeton } })
      .then(({ data, error }) => (data ? setArrivee(data.arrive_a) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, [id, jeton]);

  return (
    <Coquille actif="Accueil">
      <div className="m-salut">
        <h1>Présence en salle</h1>
      </div>
      {arrivee && (
        <section className="m-carte" role="status">
          <p className="k-message">
            <CheckCircle weight="fill" aria-hidden="true" />
            Arrivée enregistrée à {heure(arrivee)}.
          </p>
          <p className="m-sec">
            Vous êtes compté présent de cette heure jusqu'à la fin de la séance. La présence est validée à partir de 85 % de la durée.
          </p>
          <Link className="m-btn m-btn--encre" to="/presences">Voir mes présences</Link>
        </section>
      )}
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {!arrivee && !erreur && <p className="m-sec">Enregistrement de votre arrivée…</p>}
    </Coquille>
  );
}
