import { useEffect, useState } from "react";
import { CheckCircle, Clock, FileText, WarningCircle, XCircle, type Icon } from "@phosphor-icons/react";
import { heure, jourDe, nomDuJour } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import "./presences.css";

type Ligne = components["schemas"]["MaPresence"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const STATUTS: Record<string, { texte: string; icone: Icon; classe: string }> = {
  present: { texte: "Présence validée", icone: CheckCircle, classe: "ok" },
  en_retard: { texte: "Retard", icone: Clock, classe: "retard" },
  absent: { texte: "Absence", icone: XCircle, classe: "absent" },
  justifie: { texte: "Absence justifiée", icone: FileText, classe: "justifie" },
};
const valide = (l: Ligne) => l.statut === "present" || l.statut === "en_retard";
const pourcent = (n: number, total: number) => (total ? Math.round((n / total) * 100) : 0);

/** L'étudiant voit ses présences : le bilan, puis chaque EC et chaque séance (SPEC F5). */
export default function MesPresences() {
  const [lignes, setLignes] = useState<Ligne[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  useEffect(() => {
    api
      .GET("/presences/moi")
      .then(({ data, error }) => (data ? setLignes(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, []);

  const parEC = new Map<number, Ligne[]>();
  for (const l of lignes ?? []) parEC.set(l.ec_id, [...(parEC.get(l.ec_id) ?? []), l]);

  return (
    <Coquille actif="Présences">
      <div className="m-salut">
        <h1>Mes présences</h1>
        <p>Une séance est validée quand vous en suivez au moins 85 %. Le calcul est fait à la fin de chaque séance.</p>
      </div>
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {lignes && lignes.length === 0 && (
        <p className="m-sec">Aucune séance terminée pour l'instant. Vos présences apparaîtront ici après votre premier cours.</p>
      )}
      {lignes && lignes.length > 0 && (
        <>
          <Bilan lignes={lignes} />
          <div className="pr-ecs">
            {[...parEC.values()].map((l) => (
              <CarteEC key={l[0].ec_id} lignes={l} />
            ))}
          </div>
        </>
      )}
      {!lignes && !erreur && <p className="m-sec">Chargement…</p>}
    </Coquille>
  );
}

/** Bloc fort : l'assiduité en un chiffre, avec son anneau et le détail par statut. */
function Bilan({ lignes }: { lignes: Ligne[] }) {
  const taux = pourcent(lignes.filter(valide).length, lignes.length);
  const compte = (s: string) => lignes.filter((l) => l.statut === s).length;
  const R = 52;
  const tour = 2 * Math.PI * R;
  return (
    <section className="pr-bloc" aria-labelledby="pr-bilan">
      <div className="pr-anneau" role="img" aria-label={`${taux} % des séances validées`}>
        <svg viewBox="0 0 120 120" aria-hidden="true">
          <circle cx="60" cy="60" r={R} className="pr-anneau__piste" />
          {taux > 0 && (
            <circle cx="60" cy="60" r={R} className="pr-anneau__plein" strokeDasharray={`${(taux / 100) * tour} ${tour}`} />
          )}
        </svg>
        <p>
          {taux}
          <small>%</small>
        </p>
      </div>
      <div className="pr-bloc__texte">
        <h2 id="pr-bilan">
          {lignes.filter(valide).length > 1 ? `${lignes.filter(valide).length} séances validées` : `${lignes.filter(valide).length} séance validée`}{" "}
          sur {lignes.length}
        </h2>
        <ul className="pr-compteurs">
          {Object.entries(STATUTS).map(([cle, s]) => (
            <li key={cle}>
              <strong>{compte(cle)}</strong> {s.texte.toLowerCase()}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function CarteEC({ lignes }: { lignes: Ligne[] }) {
  const e = lignes[0];
  const ok = lignes.filter(valide).length;
  return (
    <article className="m-carte pr-ec" aria-labelledby={`pr-ec${e.ec_id}`}>
      <header className="pr-ec__tete">
        <div>
          <h3 id={`pr-ec${e.ec_id}`}>{e.ec_intitule}</h3>
          <p className="m-sec">{e.ec_code}</p>
        </div>
        <p className="pr-ec__chiffre">
          <strong>{pourcent(ok, lignes.length)} %</strong>
          <span>{ok} sur {lignes.length}</span>
        </p>
      </header>
      <ul className="pr-seances">
        {lignes.map((l) => {
          const s = STATUTS[l.statut] ?? STATUTS.absent;
          return (
            <li key={l.seance_id}>
              <span className="pr-quand">
                {nomDuJour(jourDe(new Date(l.debut)))}
                <span>{l.type}, {heure(l.debut)} – {heure(l.fin)}</span>
              </span>
              <span className={`pr-statut pr-statut--${s.classe}`}>
                <s.icone weight="fill" aria-hidden="true" />
                {s.texte}
                <span className="pr-taux">{Math.round(l.taux)} %</span>
              </span>
            </li>
          );
        })}
      </ul>
    </article>
  );
}
