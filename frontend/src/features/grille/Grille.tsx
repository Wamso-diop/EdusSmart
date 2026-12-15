import { useState, type FormEvent } from "react";
import { CheckCircle, FileXls, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import "./grille.css";

type Ligne = components["schemas"]["LigneGrille"];
type Bilan = components["schemas"]["BilanGrille"];
type Texte = "filiere" | "code_ue" | "intitule_ue" | "code_ec" | "intitule_ec";
type Nombre = "semestre" | "credits_ue" | "cm" | "td" | "tp" | "tpe" | "th" | "credits_ec";

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const TEXTES: [Texte, string][] = [
  ["filiere", "Filière"],
  ["code_ue", "Code UE"],
  ["intitule_ue", "Intitulé UE"],
  ["code_ec", "Code EC"],
  ["intitule_ec", "Intitulé EC"],
];
const NOMBRES: [Nombre, string][] = [
  ["semestre", "Semestre"],
  ["credits_ue", "Crédits UE"],
  ["credits_ec", "Crédits EC"],
  ["cm", "CM"],
  ["td", "TD"],
  ["tp", "TP"],
  ["tpe", "TPE"],
  ["th", "TH"],
];

const pluriel = (n: number, mot: string) => `${n} ${mot}${n > 1 ? "s" : ""}`;

/** Scolarité et administrateur : importer la grille, corriger les anomalies sur place, publier (SPEC F2). */
export default function Grille() {
  const [fichier, setFichier] = useState<File | null>(null);
  const [lignes, setLignes] = useState<Ligne[] | null>(null);
  const [valide, setValide] = useState(false);
  const [modifie, setModifie] = useState(false);
  const [bilan, setBilan] = useState<Bilan | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [occupe, setOccupe] = useState(false);

  const recevoir = (r: { valide: boolean; lignes: Ligne[] }) => {
    setLignes(r.lignes);
    setValide(r.valide);
    setModifie(false);
  };

  // Toutes les requêtes passent ici : un seul état d'attente et d'erreur.
  const appel = async (fn: () => Promise<void>) => {
    setOccupe(true);
    setErreur(null);
    try {
      await fn();
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setOccupe(false);
    }
  };

  const lire = (e: FormEvent) => {
    e.preventDefault();
    if (!fichier) return;
    setBilan(null);
    void appel(async () => {
      const { data, error } = await api.POST("/grille/lire", {
        body: { fichier: fichier as unknown as string },
        bodySerializer: () => {
          const donnees = new FormData();
          donnees.append("fichier", fichier);
          return donnees;
        },
      });
      if (data) recevoir(data);
      else setErreur(messageErreur(error));
    });
  };

  const verifier = () =>
    appel(async () => {
      const { data, error } = await api.POST("/grille/verifier", { body: { lignes: lignes! } });
      if (data) recevoir(data);
      else setErreur(messageErreur(error));
    });

  const publier = () =>
    appel(async () => {
      const { data, error, response } = await api.POST("/grille/publier", { body: { lignes: lignes! } });
      if (data) {
        setBilan(data);
        setLignes(null);
        setFichier(null);
      } else if (response.status === 422) recevoir(error as unknown as { valide: boolean; lignes: Ligne[] });
      else setErreur(messageErreur(error));
    });

  const corriger = (numero: number, champ: Texte | Nombre, valeur: string | number | null) => {
    setLignes((l) => l?.map((x) => (x.numero === numero ? { ...x, [champ]: valeur } : x)) ?? null);
    setModifie(true);
  };

  const anomalies = lignes?.filter((x) => x.erreurs.length) ?? [];

  return (
    <Coquille actif="Grille" role="gestion">
      <div className="m-salut">
        <h1>Grille des enseignements</h1>
        <p>Importez la grille, corrigez les anomalies signalées, puis publiez les UE et les EC.</p>
      </div>

      <section className="m-carte g-carte" aria-labelledby="g-import">
        <h2 id="g-import">Importer la grille</h2>
        <p className="m-sec">
          Un classeur .xlsx, une ligne par EC, avec les colonnes : département, filière, niveau, semestre, centre
          d'intérêt, code UE, intitulé UE, crédits UE, code EC, intitulé EC, CM, TD, TP, TPE, TH, crédits EC.
        </p>
        <form className="k-formulaire" onSubmit={lire}>
          <label className="k-fichier k-depot">
            <FileXls aria-hidden="true" />
            <span>{fichier ? fichier.name : "Choisir le fichier Excel"}</span>
            <span className="k-depot__aide">{fichier ? "Choisir un autre fichier" : "ou déposez-le ici, au format .xlsx"}</span>
            <input
              type="file"
              accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
              onChange={(e) => setFichier(e.target.files?.[0] ?? null)}
            />
          </label>
          <button className="m-btn m-btn--trait" type="submit" disabled={!fichier || occupe}>
            Vérifier le fichier
          </button>
        </form>

        <div aria-live="polite" className="k-rapport">
          {erreur && (
            <p className="k-message k-message--erreur" role="alert">
              <WarningCircle weight="fill" aria-hidden="true" />
              {erreur}
            </p>
          )}
          {bilan && (
            <p className="k-message">
              <CheckCircle weight="fill" aria-hidden="true" />
              Grille publiée : {bilan.ue} UE, {bilan.ec} {bilan.ec > 1 ? "nouveaux EC" : "nouvel EC"} et{" "}
              {pluriel(bilan.liens, "rattachement")} entre UE et EC.
            </p>
          )}
          {lignes && valide && !modifie && (
            <>
              <p className="k-message">
                <CheckCircle weight="fill" aria-hidden="true" />
                {pluriel(lignes.length, "ligne")}, aucune anomalie. La grille est prête à être publiée.
              </p>
              <button className="m-btn m-btn--encre" onClick={publier} disabled={occupe}>
                Publier la grille
              </button>
            </>
          )}
          {lignes && !valide && !modifie && (
            <p className="k-message k-message--erreur">
              <WarningCircle weight="fill" aria-hidden="true" />
              {pluriel(anomalies.length, "ligne")} sur {lignes.length} à corriger. Rien n'est publié tant qu'il reste
              une anomalie.
            </p>
          )}
        </div>
      </section>

      {anomalies.length > 0 && (
        <section className="g-anomalies" aria-labelledby="g-corriger">
          <div className="g-barre">
            <h2 id="g-corriger">Lignes à corriger</h2>
            <button className="m-btn m-btn--encre" onClick={verifier} disabled={occupe || !modifie}>
              Vérifier à nouveau
            </button>
          </div>
          <ul className="g-liste">
            {anomalies.map((x) => (
              <LigneACorriger key={x.numero} ligne={x} onCorriger={corriger} />
            ))}
          </ul>
        </section>
      )}
    </Coquille>
  );
}

function LigneACorriger({
  ligne: x,
  onCorriger,
}: {
  ligne: Ligne;
  onCorriger: (numero: number, champ: Texte | Nombre, valeur: string | number | null) => void;
}) {
  const id = `g-l${x.numero}`;
  return (
    <li className="g-ligne" aria-labelledby={id}>
      <h3 id={id}>
        Ligne {x.numero} <span className="m-sec">{[x.filiere, x.code_ec, x.intitule_ec].filter(Boolean).join(", ")}</span>
      </h3>
      <ul className="g-erreurs">
        {x.erreurs.map((e) => (
          <li key={e}>
            <WarningCircle weight="fill" aria-hidden="true" />
            {e}
          </li>
        ))}
      </ul>
      <div className="g-champs">
        {TEXTES.map(([champ, label]) => (
          <label key={champ} className="g-champ g-champ--large">
            {label}
            <input
              value={x[champ] ?? ""}
              maxLength={200}
              onChange={(e) => onCorriger(x.numero, champ, e.target.value)}
            />
          </label>
        ))}
        {NOMBRES.map(([champ, label]) => (
          <label key={champ} className="g-champ">
            {label}
            <input
              type="number"
              inputMode="decimal"
              min={0}
              step="any"
              value={x[champ] ?? ""}
              onChange={(e) => onCorriger(x.numero, champ, e.target.value === "" ? null : Number(e.target.value))}
            />
          </label>
        ))}
      </div>
    </li>
  );
}
