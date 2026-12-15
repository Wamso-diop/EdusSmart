import { useCallback, useEffect, useId, useState, type FormEvent } from "react";
import { DownloadSimple, FilePdf, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type Support = components["schemas"]["SupportPublic"];
const TAILLE_MAX = 20 * 1024 * 1024; // même limite que le serveur, qui revérifie tout
const RESEAU = "Pas de connexion internet. Réessayez quand le réseau revient.";

const taille = (o: number) => (o < 1024 * 1024 ? `${Math.max(1, Math.round(o / 1024))} Ko` : `${(o / 1024 / 1024).toFixed(1).replace(".", ",")} Mo`);
const date = (iso: string) => new Date(iso).toLocaleDateString("fr-FR", { day: "numeric", month: "short", timeZone: "Africa/Douala" });

/** Supports PDF de l'EC : la classe les télécharge, l'enseignant du cours en dépose. */
export function Supports({ seanceId, enseignant }: { seanceId: number; enseignant: boolean }) {
  const [liste, setListe] = useState<Support[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);

  const charger = useCallback(
    () =>
      api
        .GET("/seances/{seance_id}/supports", { params: { path: { seance_id: seanceId } } })
        .then(({ data, error }) => (data ? setListe(data) : setErreur(messageErreur(error))))
        .catch(() => setErreur(RESEAU)),
    [seanceId],
  );
  useEffect(() => {
    void charger();
  }, [charger]);

  const telecharger = async (s: Support) => {
    setErreur(null);
    try {
      const { data, error } = await api.GET("/seances/{seance_id}/supports/{support_id}/fichier", {
        params: { path: { seance_id: seanceId, support_id: s.id } },
        parseAs: "blob",
      });
      if (!(data instanceof Blob)) return setErreur(messageErreur(error));
      const url = URL.createObjectURL(data);
      const lien = Object.assign(document.createElement("a"), { href: url, download: `${s.titre}${s.version > 1 ? ` v${s.version}` : ""}.pdf` });
      lien.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      setErreur(RESEAU);
    }
  };

  return (
    <div className="s-contenu">
      {enseignant && <Depot seanceId={seanceId} onFait={() => void charger()} />}
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {liste?.length === 0 && (
        <div className="cv-vide">
          <FilePdf aria-hidden="true" />
          <p className="cv-vide__titre">Aucun support pour cet EC.</p>
          <p className="m-sec">{enseignant ? "Déposez le premier PDF ci-dessus : la classe pourra le télécharger." : "L'enseignant n'a pas encore déposé de support pour cet EC."}</p>
        </div>
      )}
      <ul className="s-supports">
        {liste?.map((s) => (
          <li key={s.id}>
            <button type="button" className="cv-support" onClick={() => void telecharger(s)}>
              <FilePdf aria-hidden="true" />
              <span>
                {s.titre}
                <span className="m-sec">
                  {s.version > 1 ? `Version ${s.version}, ` : ""}
                  {taille(s.taille)}, déposé le {date(s.depose_le)}
                </span>
              </span>
              <DownloadSimple aria-hidden="true" />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Depot({ seanceId, onFait }: { seanceId: number; onFait: () => void }) {
  const id = useId();
  const [titre, setTitre] = useState("");
  const [fichier, setFichier] = useState<File | null>(null);
  const [cle, setCle] = useState(0); // remet le champ fichier à zéro après un dépôt
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  const soumettre = async (e: FormEvent) => {
    e.preventDefault();
    setErreur(null);
    if (!titre.trim()) return setErreur("Donnez un titre au support.");
    if (!fichier) return setErreur("Choisissez le fichier PDF.");
    if (fichier.type && fichier.type !== "application/pdf") return setErreur("Déposez un fichier PDF.");
    if (fichier.size > TAILLE_MAX) return setErreur("Le PDF dépasse 20 Mo. Compressez-le ou découpez-le.");
    setEnvoi(true);
    try {
      const { data, error } = await api.POST("/seances/{seance_id}/supports", {
        params: { path: { seance_id: seanceId } },
        body: { titre, fichier: fichier as unknown as string },
        bodySerializer: () => {
          const donnees = new FormData();
          donnees.append("titre", titre.trim());
          donnees.append("fichier", fichier);
          return donnees;
        },
      });
      if (!data) return setErreur(messageErreur(error));
      setTitre("");
      setFichier(null);
      setCle((c) => c + 1);
      onFait();
    } catch {
      setErreur(RESEAU);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <form className="cv-depot" onSubmit={soumettre} noValidate>
      <div className="pl-champ">
        <label htmlFor={`${id}-titre`}>Titre du support</label>
        <input id={`${id}-titre`} className="c-liste" value={titre} maxLength={120} onChange={(e) => setTitre(e.target.value)} placeholder="Chapitre 2 : méthode de Newton" />
      </div>
      <div className="pl-champ">
        <label htmlFor={`${id}-pdf`}>Fichier PDF (20 Mo au plus)</label>
        <input key={cle} id={`${id}-pdf`} className="c-liste cv-fichier" type="file" accept="application/pdf" onChange={(e) => setFichier(e.target.files?.[0] ?? null)} />
      </div>
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      <button className="m-btn m-btn--encre" disabled={envoi}>{envoi ? "Dépôt…" : "Déposer"}</button>
    </form>
  );
}
