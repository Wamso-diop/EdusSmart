import { useEffect, useState } from "react";
import { Link, useLocation, useSearchParams } from "react-router";
import { ArrowClockwise, Broadcast, CaretLeft, CaretRight, CheckCircle, Clock, Plus, VideoCamera, WarningCircle, XCircle } from "@phosphor-icons/react";
import { rolePrincipal, useSession } from "@/features/auth/session";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import { ActionSeance, type Action } from "./ActionSeance";
import { ajouter, debutDu, etatSeance, heure, jourCourt, jourDe, lundi, nomDuJour } from "./semaine";
import "./emploi.css";

type Seance = components["schemas"]["SeancePublique"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const TYPES: Record<string, string> = { CM: "Cours magistral", TD: "Travaux dirigés", TP: "Travaux pratiques" };
const lieu = (s: Seance) =>
  s.mode === "en_ligne" ? "en ligne" : s.mode === "hybride" ? `hybride, ${s.salle}` : `en salle ${s.salle}`;
const duree = (s: Seance) => (Date.parse(s.fin) - Date.parse(s.debut)) / 3_600_000;
const heures = (n: number) => `${n.toLocaleString("fr-FR", { maximumFractionDigits: 1 })} h`;
const volume = (l: Seance[]) => {
  const t = l.filter((s) => s.statut !== "annulee");
  return t.length ? `${t.length > 1 ? `${t.length} séances` : "Une séance"}, ${heures(t.reduce((n, s) => n + duree(s), 0))} de cours` : "Aucune séance";
};

/** Emploi du temps de la semaine (SPEC F3) : chacun voit les séances de son périmètre, en heure de Douala. */
export default function EmploiDuTemps() {
  const utilisateur = useSession((s) => s.utilisateur)!;
  const role = rolePrincipal(utilisateur);
  const coquille = ["etudiant", "delegue"].includes(role) ? "etudiant" : role === "enseignant" ? "enseignant" : "gestion";
  const [params, setParams] = useSearchParams();
  const aujourdhui = jourDe(new Date());
  const demandee = params.get("semaine");
  const debut = lundi(demandee && /^\d{4}-\d{2}-\d{2}$/.test(demandee) ? demandee : aujourdhui);
  const [seances, setSeances] = useState<Seance[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const planifiee = (useLocation().state as { planifiee?: string } | null)?.planifiee;
  const planificateur = utilisateur.roles.some((r) => r === "chef_departement" || r === "admin");
  const [action, setAction] = useState<Action | null>(null);
  const [fait, setFait] = useState<string | null>(null);
  const [version, setVersion] = useState(0); // relit la semaine après un report ou une annulation

  useEffect(() => {
    let actuelle = true; // une réponse lente d'une autre semaine ne remplace pas la bonne
    api
      .GET("/seances", { params: { query: { du: debutDu(debut), au: debutDu(ajouter(debut, 7)) } } })
      .then(({ data, error }) => {
        if (!actuelle) return;
        if (data) setSeances(data);
        else setErreur(messageErreur(error));
      })
      .catch(() => actuelle && setErreur(HORS_LIGNE));
    return () => {
      actuelle = false;
      setSeances(null);
      setErreur(null);
    };
  }, [debut, version]);

  const aller = (jour: string | null) =>
    setParams((p) => {
      if (jour) p.set("semaine", jour);
      else p.delete("semaine");
      return p;
    });

  const jours = Array.from({ length: 7 }, (_, i) => ajouter(debut, i));
  const parJour = (j: string) => seances?.filter((s) => jourDe(new Date(s.debut)) === j) ?? [];
  // Le dimanche n'apparaît que s'il porte une séance.
  const affiches = jours.filter((j, i) => i < 6 || parJour(j).length > 0);

  return (
    <Coquille actif="Emploi du temps" role={coquille}>
      <div className="m-salut">
        <h1>Emploi du temps</h1>
        <p>
          {coquille === "etudiant"
            ? "Les séances de votre classe, à l'heure de Douala."
            : coquille === "enseignant"
              ? "Les séances que vous assurez, à l'heure de Douala."
              : "Les séances de votre périmètre, à l'heure de Douala."}
        </p>
        {planificateur && (
          <Link to="/emploi-du-temps/planifier" className="m-btn m-btn--encre e-planifier">
            <Plus weight="bold" aria-hidden="true" /> Planifier une séance
          </Link>
        )}
      </div>

      {(fait ?? planifiee) && (
        <p className="k-message" role="status">
          <CheckCircle weight="fill" aria-hidden="true" />
          {fait ?? `Séance planifiée : ${planifiee}.`}
        </p>
      )}

      <nav className="e-semaine" aria-label="Semaine">
        <button type="button" className="m-icone-btn e-fleche" aria-label="Semaine précédente" onClick={() => aller(ajouter(debut, -7))}>
          <CaretLeft weight="bold" aria-hidden="true" />
        </button>
        <p aria-live="polite">
          Du {jourCourt(debut)} au {jourCourt(ajouter(debut, 6))}
          {seances && <span>{volume(seances)}</span>}
        </p>
        <button type="button" className="m-icone-btn e-fleche" aria-label="Semaine suivante" onClick={() => aller(ajouter(debut, 7))}>
          <CaretRight weight="bold" aria-hidden="true" />
        </button>
        {debut !== lundi(aujourdhui) && (
          <button type="button" className="m-btn m-btn--trait e-retour" onClick={() => aller(null)}>
            Cette semaine
          </button>
        )}
      </nav>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}

      {seances && <Bilan seances={seances} />}

      {seances && (
        <div className="e-jours">
          {affiches.map((j) => (
            <Jour
              key={j}
              jour={j}
              aujourdhui={j === aujourdhui}
              seances={parJour(j)}
              gestion={coquille === "gestion"}
              enseignant={coquille === "enseignant"}
              onAction={planificateur ? setAction : undefined}
            />
          ))}
        </div>
      )}
      {!seances && !erreur && <p className="m-sec">Chargement des séances…</p>}
      {action && (
        <ActionSeance
          key={`${action.genre}-${action.seance.id}`}
          action={action}
          onFermer={() => setAction(null)}
          onFait={(texte) => {
            setAction(null);
            setFait(texte);
            setVersion((v) => v + 1);
          }}
        />
      )}
    </Coquille>
  );
}

/** Bloc fort : la séance en cours ou la prochaine de la semaine affichée. */
function Bilan({ seances }: { seances: Seance[] }) {
  const tenues = seances.filter((s) => s.statut !== "annulee");
  const [maintenant] = useState(() => Date.now()); // figé à l'ouverture : l'écran ne se recompose pas seul
  const prochaine = tenues.find((s) => Date.parse(s.fin) > maintenant);
  const enCours = prochaine && Date.parse(prochaine.debut) <= maintenant;
  return (
    <section className="e-bloc" aria-labelledby="e-bloc-titre">
      {prochaine && (
        <p className="e-bloc__etat">
          {enCours ? <Broadcast weight="bold" aria-hidden="true" /> : <Clock weight="bold" aria-hidden="true" />}
          {etatSeance(prochaine.debut, prochaine.fin, maintenant)}
        </p>
      )}
      <h2 id="e-bloc-titre">{prochaine ? prochaine.ec_intitule : tenues.length ? "Toutes les séances sont passées" : "Aucune séance planifiée"}</h2>
      <p>
        {prochaine
          ? `${TYPES[prochaine.type] ?? prochaine.type}, ${nomDuJour(jourDe(new Date(prochaine.debut))).toLowerCase()} de ${heure(prochaine.debut)} à ${heure(prochaine.fin)}, ${lieu(prochaine)}.`
          : "Changez de semaine avec les flèches pour voir les autres séances."}
      </p>
    </section>
  );
}

function Jour({ jour, aujourdhui, seances, gestion, enseignant, onAction }: {
  jour: string;
  aujourdhui: boolean;
  seances: Seance[];
  gestion: boolean;
  enseignant: boolean;
  onAction?: (a: Action) => void;
}) {
  return (
    <section className="e-jour" aria-label={nomDuJour(jour)} data-aujourdhui={aujourdhui || undefined}>
      <h2>{aujourdhui ? `Aujourd'hui, ${nomDuJour(jour).toLowerCase()}` : nomDuJour(jour)}</h2>
      {seances.length === 0 ? (
        <p className="m-sec e-vide">Pas de séance.</p>
      ) : (
        <ul className="e-seances">
          {seances.map((s) => (
            <CarteSeance key={s.id} s={s} gestion={gestion} enseignant={enseignant} onAction={onAction} />
          ))}
        </ul>
      )}
    </section>
  );
}

function CarteSeance({ s, gestion, enseignant, onAction }: {
  s: Seance;
  gestion: boolean;
  enseignant: boolean;
  onAction?: (a: Action) => void;
}) {
  const [maintenant, setMaintenant] = useState(() => Date.now());
  useEffect(() => {
    const minuterie = setInterval(() => setMaintenant(Date.now()), 30_000); // le bouton apparaît sans recharger
    return () => clearInterval(minuterie);
  }, []);
  // Le serveur refuse de toute façon une séance commencée ou déjà annulée.
  const modifiable = onAction && s.statut === "planifiee" && Date.parse(s.debut) > maintenant;
  // Lien vers la salle de 10 min avant le début jusqu'à la fin, et tant qu'elle n'est pas terminée.
  // L'enseignant y va aussi pour un cours en salle : c'est là qu'il affiche le QR code.
  const rejoindre =
    !gestion && (enseignant || s.mode !== "salle") &&
    (s.statut === "en_cours" ||
      (s.statut === "planifiee" && maintenant >= Date.parse(s.debut) - 10 * 60_000 && maintenant < Date.parse(s.fin)));
  const annulee = s.statut === "annulee";
  const meta = [s.type, s.ec_code, !enseignant && s.enseignant, gestion && s.classes.map((c) => `${c.filiere} ${c.niveau}`).join(", "), lieu(s)];
  return (
    <li className="e-seance" data-annulee={annulee || undefined}>
      <p className="e-heure">
        <time dateTime={s.debut}>{heure(s.debut)}</time>
        <time dateTime={s.fin}>{heure(s.fin)}</time>
      </p>
      <div className="e-corps">
        <p className="e-intitule">{s.ec_intitule}</p>
        <p className="e-meta">{meta.filter(Boolean).join(", ")}</p>
        {s.motif && (
          <p className={annulee ? "e-motif e-motif--annulee" : "e-motif"}>
            {annulee ? <XCircle weight="fill" aria-hidden="true" /> : <ArrowClockwise weight="bold" aria-hidden="true" />}
            {annulee ? "Annulée" : "Reportée"} : {s.motif}
          </p>
        )}
      </div>
      {rejoindre && (
        <div className="e-actions">
          <Link className="m-btn m-btn--cyan" to={`/cours/${s.id}`}>
            <VideoCamera weight="fill" aria-hidden="true" />
            {enseignant ? "Ouvrir la salle" : "Rejoindre"}
          </Link>
        </div>
      )}
      {modifiable && (
        <div className="e-actions">
          <button type="button" className="m-btn m-btn--trait" onClick={() => onAction({ seance: s, genre: "reporter" })}
            aria-label={`Reporter ${s.type} ${s.ec_intitule}`}>
            Reporter
          </button>
          <button type="button" className="m-btn m-btn--trait" onClick={() => onAction({ seance: s, genre: "annuler" })}
            aria-label={`Annuler ${s.type} ${s.ec_intitule}`}>
            Annuler
          </button>
        </div>
        )}
    </li>
  );
}
