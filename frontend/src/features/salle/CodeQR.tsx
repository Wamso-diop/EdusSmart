import { useEffect, useState } from "react";
import { renderSVG } from "uqr";
import { api, messageErreur } from "@/lib/api/client";

/** QR code tournant affiché en salle : un nouveau jeton toutes les 30 s (SPEC F5). Le lien ouvre
 * EduSmart sur le téléphone de l'étudiant, qui l'a scanné avec son appareil photo. */
export function CodeQR({ seanceId }: { seanceId: number }) {
  const [code, setCode] = useState<{ svg: string; reste: number } | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);

  useEffect(() => {
    let actif = true;
    let suivant: ReturnType<typeof setTimeout>;
    const charger = () =>
      api
        .GET("/seances/{seance_id}/qr", { params: { path: { seance_id: seanceId } } })
        .then(({ data, error }) => {
          if (!actif) return;
          if (!data) return setErreur(messageErreur(error));
          setErreur(null);
          const lien = `${location.origin}/scan/${seanceId}?j=${data.jeton}`;
          setCode({ svg: renderSVG(lien, { border: 2 }), reste: data.expire_dans });
          suivant = setTimeout(charger, data.expire_dans * 1000 + 200);
        })
        .catch(() => {
          if (!actif) return;
          setErreur("Connexion perdue : le QR code reprendra dès le retour du réseau.");
          suivant = setTimeout(charger, 5000);
        });
    void charger();
    return () => {
      actif = false;
      clearTimeout(suivant);
    };
  }, [seanceId]);

  return (
    <div className="cv-qr" role="region" aria-label="QR code de présence">
      {code && (
        // SVG produit localement par uqr à partir de notre propre lien : pas de contenu externe.
        <div className="cv-qr__image" dangerouslySetInnerHTML={{ __html: code.svg }} />
      )}
      <div className="cv-qr__texte">
        <p className="s-scene__titre">Scannez pour signaler votre présence</p>
        <p>Avec l'appareil photo du téléphone. Le code change toutes les 30 secondes : une photo ne sert à rien.</p>
        {erreur && <p role="alert">{erreur}</p>}
      </div>
    </div>
  );
}
