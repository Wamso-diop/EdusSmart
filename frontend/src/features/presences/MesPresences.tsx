import { useEffect, useState } from "react";
import { CheckCircle, Clock, FileText, WarningCircle, XCircle, type Icon } from "@phosphor-icons/react";
import { heure, jourDe, nomDuJour } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import { Justifier } from "./Justifier";
import "@/features/comptes/comptes.css";
import "@/features/seances/emploi.css";
import "./presences.css";

type Ligne = components["schemas"]["MaPresence"];
type Justificatif = components["schemas"]["JustificatifPublic"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const STATUTS: Record<string, { texte: string; icone: Icon; classe: string }> = {
  present: { texte: "Présence validée", icone: CheckCircle, classe: "ok" },
  en_retard: { texte: "Retard", icone: Clock, classe: "retard" },
  absent: { texte: "Absence", icone: XCircle, classe: "absent" },
  justifie: { texte: "Absence justifiée", icone: FileText, classe: "justifie" },
};
const valide = (l: Ligne) => l.statut === "present" || l.statut === "en_retard";
// « absence justifiée » → « absences justifiées » : chaque mot prend un s
const pluriel = (texte: string, n: number) => (n > 1 ? texte.replace(/(\S+)/g, "$1s") : texte);
const pourcent = (n: number, total: number) => (total ? Math.round((n / total) * 100) : 0);

/** L'étudiant voit ses présences : le bilan, puis chaque EC et chaque séance (SPEC F5). */
export default function MesPresences() {
  const [lignes, setLignes] = useState<Ligne[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [justifs, setJustifs] = useState<Justificatif[]>([]);
  const [aJustifier, setAJustifier] = useState<Ligne | null>(null);
  const [annonce, setAnnonce] = useState<string | null>(null);
  const [regles, setRegles] = useState<components["schemas"]["Regles"] | null>(null);
  useEffect(() => {
    api
      .GET("/presences/regles")
      .then(({ data }) => data && setRegles(data))
      .catch(() => {});
    api
      .GET("/presences/moi")
      .then(({ data, error }) => (data ? setLignes(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
    // sans la liste des justificatifs, la page reste utile : on n'affiche simplement pas leur état
    api
      .GET("/justificatifs/moi")
      .then(({ data }) => data && setJustifs(data))
      .catch(() => {});
  }, []);

  // le plus récent d'abord (ordre du serveur) : c'est lui qui donne l'état de la séance
  const dernier = new Map<number, Justificatif>();
  for (const j of justifs) if (!dernier.has(j.seance_id)) dernier.set(j.seance_id, j);

  const parEC = new Map<number, Ligne[]>();
  for (const l of lignes ?? []) parEC.set(l.ec_id, [...(parEC.get(l.ec_id) ?? []), l]);

  return (
    <Coquille actif="Présences">
      <div className="m-salut">
        <h1>Mes présences</h1>
        <p>Une séance est validée quand vous en suivez au moins 85 %. Le calcul est fait à la fin de chaque séance.</p>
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
      {lignes && lignes.length === 0 && (
        <p className="m-sec">Aucune séance terminée pour l'instant. Vos présences apparaîtront ici après votre premier cours.</p>
      )}
      {lignes && lignes.length > 0 && (
        <>
          <Bilan lignes={lignes} />
          <div className="pr-ecs">
            {[...parEC.values()].map((l) => (
              <CarteEC key={l[0].ec_id} lignes={l} justifs={dernier} onJustifier={setAJustifier} seuil={regles?.seuil_absences} />
            ))}
          </div>
        </>
      )}
      {!lignes && !erreur && <p className="m-sec">Chargement…</p>}
      {aJustifier && (
        <Justifier
          ligne={aJustifier}
          onFermer={() => setAJustifier(null)}
          onFait={(j) => {
            setJustifs((liste) => [j, ...liste]);
            setAJustifier(null);
            setAnnonce("Justificatif envoyé. La scolarité va l'examiner.");
          }}
        />
      )}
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
              <strong>{compte(cle)}</strong> {pluriel(s.texte.toLowerCase(), compte(cle))}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

type PropsEC = { lignes: Ligne[]; justifs: Map<number, Justificatif>; onJustifier: (l: Ligne) => void; seuil?: number };

function CarteEC({ lignes, justifs, onJustifier, seuil }: PropsEC) {
  const e = lignes[0];
  const ok = lignes.filter(valide).length;
  const absences = lignes.filter((l) => l.statut === "absent").length;
  return (
    <article className="m-carte pr-ec" aria-labelledby={`pr-ec${e.ec_id}`}>
      <header className="pr-ec__tete">
        <div>
          <h3 id={`pr-ec${e.ec_id}`}>{e.ec_intitule}</h3>
          <p className="m-sec">{e.ec_code}</p>
        </div>
        <p className="pr-ec__chiffre num">
          <strong>{pourcent(ok, lignes.length)} %</strong>
          <span>{ok} sur {lignes.length}</span>
        </p>
      </header>
      {seuil !== undefined && absences > seuil && (
        <p className="pr-alerte" role="status">
          <WarningCircle weight="fill" aria-hidden="true" />
          {absences} absences non justifiées dans cet EC, au-delà de la limite de {seuil}. Justifiez-les ou voyez la scolarité.
        </p>
      )}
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
              </span>
              <span className="pr-taux num">
                <span className="sr-only">suivie à </span>
                {Math.round(l.taux)} %
              </span>
              <EtatJustificatif ligne={l} j={justifs.get(l.seance_id)} onJustifier={onJustifier} />
            </li>
          );
        })}
      </ul>
    </article>
  );
}

/** Sous une absence ou un retard : justificatif en cours, refusé (avec le motif), ou bouton pour en déposer un. */
function EtatJustificatif({ ligne: l, j, onJustifier }: { ligne: Ligne; j?: Justificatif; onJustifier: (l: Ligne) => void }) {
  if (l.statut !== "absent" && l.statut !== "en_retard") return null;
  if (j?.statut === "en_attente")
    return (
      <p className="pr-justif">
        <Clock aria-hidden="true" />
        Justificatif envoyé, en cours d'examen par la scolarité.
      </p>
    );
  return (
    <div className="pr-justif">
      {j?.statut === "refuse" && (
        <p className="pr-justif__refus">Justificatif refusé{j.commentaire ? ` : ${j.commentaire}` : "."}</p>
      )}
      <button type="button" className="m-btn m-btn--trait" onClick={() => onJustifier(l)}>
        {j?.statut === "refuse" ? "Envoyer un autre justificatif" : "Justifier"}
      </button>
    </div>
  );
}
