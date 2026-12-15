import { useEffect, useState } from "react";
import { Link } from "react-router";
import { Broadcast, CalendarBlank, CaretRight, CheckCircle, Clock, Hash, MapPin, QrCode, UserCheck, VideoCamera, WarningCircle, XCircle } from "@phosphor-icons/react";
import { quand } from "@/features/cc/commun";
import { useSession } from "@/features/auth/session";
import { ajouter, debutDu, etatSeance, heure, jourCourt, jourDe, nomDuJour } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import "./accueil.css";

type Seance = components["schemas"]["SeancePublique"];
type CC = components["schemas"]["MonCC"];
type Presence = components["schemas"]["MaPresence"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const TYPES: Record<string, string> = { CM: "Cours magistral", TD: "Travaux dirigés", TP: "Travaux pratiques" };
const lieu = (s: Seance) =>
  s.mode === "en_ligne" ? "en ligne" : s.mode === "hybride" ? `hybride, ${s.salle}` : `en salle ${s.salle}`;
// L'étudiant voit qui enseigne ; l'enseignant voit à quelle classe.
const qui = (s: Seance, prof: boolean) => (prof ? s.classes.map((c) => `${c.filiere} ${c.niveau}`).join(", ") : s.enseignant);
const heuresDe = (l: Seance[]) =>
  `${l.reduce((t, s) => t + (Date.parse(s.fin) - Date.parse(s.debut)) / 3_600_000, 0).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} h`;
const initiales = (nom: string) => nom.split(/\s+/).map((m) => m[0]).slice(0, 2).join("").toUpperCase();
// Frise de la journée (ordinateur) : de 7 h à 19 h, heure de Douala.
const DEBUT_FRISE = 7 * 60;
const DUREE_FRISE = 12 * 60;
const minutes = (iso: string) => {
  const [h, m] = heure(iso).split(" h ").map(Number);
  return h * 60 + m;
};
const pct = (min: number) => `${(Math.min(Math.max(min - DEBUT_FRISE, 0), DUREE_FRISE) / DUREE_FRISE) * 100}%`;
const heuresFrise = Array.from({ length: 11 }, (_, i) => (i + 8) * 60);

/** Accueil de l'étudiant et de l'enseignant : le prochain cours en grand, puis la journée et les
jours qui viennent. L'API /seances ne renvoie déjà que les séances du périmètre de chacun. */
export default function AccueilEtudiant() {
  const prenom = useSession((s) => s.utilisateur?.prenom);
  const prof = useSession((s) => s.utilisateur?.roles.includes("enseignant") ?? false);
  const [seances, setSeances] = useState<Seance[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [maintenant, setMaintenant] = useState(() => Date.now());
  const aujourdhui = jourDe(new Date(maintenant));

  useEffect(() => {
    const minuterie = setInterval(() => setMaintenant(Date.now()), 30_000); // compte à rebours
    return () => clearInterval(minuterie);
  }, []);

  useEffect(() => {
    api
      .GET("/seances", { params: { query: { du: debutDu(aujourdhui), au: debutDu(ajouter(aujourdhui, 8)) } } })
      .then(({ data, error }) => (data ? setSeances(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, [aujourdhui]);

  const tenues = seances?.filter((s) => s.statut !== "annulee") ?? [];
  const prochaine = tenues.find((s) => Date.parse(s.fin) > maintenant);
  const duJour = seances?.filter((s) => jourDe(new Date(s.debut)) === aujourdhui) ?? [];
  const suivantes = tenues.filter((s) => jourDe(new Date(s.debut)) !== aujourdhui && s !== prochaine).slice(0, prof ? 6 : 4);
  const nbJour = duJour.filter((s) => s.statut !== "annulee").length;

  return (
    <Coquille actif="Accueil" role={prof ? "enseignant" : "etudiant"}>
      <div className="m-salut">
        <h1>Bonjour{prenom ? `, ${prenom}` : ""}</h1>
        <p>
          {nomDuJour(aujourdhui)}.{" "}
          {seances && (nbJour === 0 ? "Pas de cours aujourd'hui." : nbJour === 1 ? "Une séance aujourd'hui." : `${nbJour} séances aujourd'hui.`)}
        </p>
      </div>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}

      <div className="m-grille">
        <div className="m-col">
          {seances && <ProchainCours s={prochaine} maintenant={maintenant} prof={prof} />}

          {seances && duJour.length > 0 && (
            <section className="m-carte m-jour-carte" aria-labelledby="jour-titre">
              <div className="m-carte__tete">
                <h2 id="jour-titre">Aujourd'hui</h2>
                <Link className="m-lien" to="/emploi-du-temps">Toute la semaine</Link>
              </div>
              <Frise seances={duJour} maintenant={maintenant} />
              <ol className="m-jour">
                {duJour.map((s) => (
                  <LigneJour key={s.id} s={s} maintenant={maintenant} prof={prof} />
                ))}
              </ol>
            </section>
          )}
        </div>

        <div className="m-col">
          {!prof && <ProchainCC maintenant={maintenant} />}
          {!prof && <Assiduite />}
          {seances && (
            <section className="m-carte m-suite" aria-labelledby="suite-titre">
              <div className="m-carte__tete">
                <h2 id="suite-titre">Les jours qui viennent</h2>
                <Link className="m-lien" to="/emploi-du-temps" aria-label="Emploi du temps de la semaine">
                  Planning
                  <CaretRight weight="bold" aria-hidden="true" />
                </Link>
              </div>
              {tenues.length > 0 && (
                <p className="m-sec a-volume">
                  D'ici au {jourCourt(ajouter(aujourdhui, 7))} : {tenues.length > 1 ? `${tenues.length} séances` : "une séance"},{" "}
                  {heuresDe(tenues)} de cours.
                </p>
              )}
              {suivantes.length === 0 ? (
                <p className="m-sec">Aucune autre séance planifiée cette semaine.</p>
              ) : (
                <ol className="m-jour">
                  {suivantes.map((s) => (
                    <li key={s.id}>
                      <time dateTime={s.debut}>
                        {heure(s.debut)}
                        <span>{nomDuJour(jourDe(new Date(s.debut))).split(" ")[0]}</span>
                      </time>
                      <div>
                        <p className="m-ec">{s.ec_intitule}</p>
                        <p className="m-sec">{s.type}, {qui(s, prof)}, {lieu(s)}</p>
                      </div>
                    </li>
                  ))}
                </ol>
              )}
            </section>
          )}
        </div>
      </div>
      {!seances && !erreur && <p className="m-sec">Chargement de vos cours…</p>}
    </Coquille>
  );
}

/** Bloc fort : le prochain cours, avec son compte à rebours. */
function ProchainCours({ s, maintenant, prof }: { s: Seance | undefined; maintenant: number; prof: boolean }) {
  if (!s)
    return (
      <section className="m-seance" aria-labelledby="seance-titre">
        <div className="m-seance__principal">
          <p className="m-seance__etat">
            <CalendarBlank weight="bold" aria-hidden="true" />
            Semaine dégagée
          </p>
          <h2 id="seance-titre">Aucun cours prévu dans les 7 prochains jours</h2>
          <p className="m-seance__meta">Les nouvelles séances apparaissent ici dès que le département les planifie.</p>
        </div>
      </section>
    );
  const enCours = Date.parse(s.debut) <= maintenant;
  // « Rejoindre » actif 10 min avant le début (SPEC F4) ; rien à rejoindre pour un cours en salle.
  const enLigne = s.mode !== "salle";
  const ouvre = Date.parse(s.debut) - 10 * 60_000;
  return (
    <section className="m-seance" aria-labelledby="seance-titre">
      <div className="m-seance__principal">
        <p className="m-seance__etat" aria-live="polite">
          {enCours ? <Broadcast weight="bold" aria-hidden="true" /> : <Clock weight="bold" aria-hidden="true" />}
          {etatSeance(s.debut, s.fin, maintenant)}
        </p>
        <h2 id="seance-titre">{s.ec_intitule}</h2>
        <p className="m-seance__meta">
          {TYPES[s.type] ?? s.type} {prof ? "pour" : "avec"} {qui(s, prof)}
          {enLigne || prof ? `, ${lieu(s)}` : ""}, de {heure(s.debut)} à {heure(s.fin)}.
        </p>
        {s.motif && <p className="m-seance__meta">Reportée : {s.motif}</p>}
        {prof ? (
          // L'enseignant ouvre la séance quand il veut : il y démarre le cours ou affiche le QR (en salle).
          <div className="m-seance__actions">
            <Link className="m-btn m-btn--cyan" to={`/cours/${s.id}`}>
              {enLigne ? <VideoCamera weight="fill" aria-hidden="true" /> : <QrCode weight="bold" aria-hidden="true" />}
              {enLigne ? "Ouvrir la salle" : "Ouvrir le QR de présence"}
            </Link>
          </div>
        ) : !enLigne ? (
          // Cours en salle : rien à rejoindre en ligne, l'aplat dit où aller et comment la présence est prise.
          <p className="a-salle">
            <MapPin weight="bold" aria-hidden="true" />
            <span>
              <strong>{s.salle}</strong>
              La présence se prend en scannant le QR code affiché en salle.
            </span>
          </p>
        ) : (
          <div className="m-seance__actions">
            {maintenant >= ouvre ? (
              <Link className="m-btn m-btn--cyan" to={`/cours/${s.id}`}>
                <VideoCamera weight="fill" aria-hidden="true" />
                Rejoindre le cours
              </Link>
            ) : (
              <button className="m-btn m-btn--cyan" disabled>
                <VideoCamera weight="fill" aria-hidden="true" />
                Rejoindre dès {heure(new Date(ouvre).toISOString())}
              </button>
            )}
          </div>
        )}
      </div>
      <ul className="m-fiche" aria-label="Détails de la séance">
        <li>
          <span className="m-fiche__ico m-fiche__ico--avatar" aria-hidden="true">{initiales(s.enseignant)}</span>
          <span>
            <span className="m-fiche__label">Enseignant</span>
            {s.enseignant}
          </span>
        </li>
        <li>
          <span className="m-fiche__ico" aria-hidden="true"><Hash /></span>
          <span>
            <span className="m-fiche__label">EC</span>
            {s.ec_code}
          </span>
        </li>
        <li>
          <span className="m-fiche__ico" aria-hidden="true"><Clock /></span>
          <span>
            <span className="m-fiche__label">Horaire</span>
            {heure(s.debut)} – {heure(s.fin)}
          </span>
        </li>
        <li>
          <span className="m-fiche__ico" aria-hidden="true"><UserCheck /></span>
          <span>
            <span className="m-fiche__label">Présence validée</span>
            Dès 85&nbsp;% suivis
          </span>
        </li>
      </ul>
    </section>
  );
}

function LigneJour({ s, maintenant, prof }: { s: Seance; maintenant: number; prof: boolean }) {
  const annulee = s.statut === "annulee";
  const finie = Date.parse(s.fin) <= maintenant;
  return (
    <li className={finie || annulee ? "m-passe" : ""}>
      <time dateTime={s.debut}>
        {heure(s.debut)}
        <span>{heure(s.fin)}</span>
      </time>
      <div>
        <p className="m-ec">{s.ec_intitule}</p>
        <p className="m-sec">{s.type}, {qui(s, prof)}, {lieu(s)}</p>
      </div>
      <span className={annulee ? "m-jour__etat m-jour__etat--annulee" : finie ? "m-jour__etat m-jour__etat--ok" : "m-jour__etat"}>
        {annulee ? <XCircle weight="fill" aria-hidden="true" /> : finie ? <CheckCircle weight="fill" aria-hidden="true" /> : <Clock aria-hidden="true" />}
        {annulee ? `Annulée : ${s.motif}` : etatSeance(s.debut, s.fin, maintenant)}
      </span>
    </li>
  );
}

function Frise({ seances, maintenant }: { seances: Seance[]; maintenant: number }) {
  const ici = minutes(new Date(maintenant).toISOString());
  return (
    <div className="m-frise" aria-hidden="true">
      <div className="m-frise__piste">
        {heuresFrise.map((m) => <span key={m} className="m-frise__ligne" style={{ insetInlineStart: pct(m) }} />)}
        {seances.filter((s) => s.statut !== "annulee").map((s) => {
          const finie = Date.parse(s.fin) <= maintenant;
          const proche = !finie && seances.find((x) => x.statut !== "annulee" && Date.parse(x.fin) > maintenant) === s;
          const Etat = finie ? CheckCircle : s.mode === "salle" ? MapPin : VideoCamera;
          return (
            <span
              key={s.id}
              className={`m-frise__bloc m-frise__bloc--${finie ? "terminee" : proche ? "a-venir" : "plus-tard"}`}
              style={{ insetInlineStart: pct(minutes(s.debut)), inlineSize: `calc(${pct(minutes(s.fin))} - ${pct(minutes(s.debut))})` }}
            >
              <span className="m-frise__titre">{s.ec_intitule}</span>
              <span className="m-frise__heure">
                <Etat weight={finie ? "fill" : "regular"} />
                {heure(s.debut)} – {heure(s.fin)}
              </span>
            </span>
          );
        })}
        {ici > DEBUT_FRISE && ici < DEBUT_FRISE + DUREE_FRISE && (
          <span className="m-frise__maintenant" style={{ insetInlineStart: pct(ici) }}>
            <span>{heure(new Date(maintenant).toISOString())}</span>
          </span>
        )}
      </div>
      <div className="m-frise__heures">
        {heuresFrise.filter((_, i) => i % 2 === 0).map((m) => (
          <span key={m} style={{ insetInlineStart: pct(m) }}>{m / 60} h</span>
        ))}
      </div>
    </div>
  );
}

/** Étudiant : le CC ouvert (ou le prochain). Rubrique masquée si la liste ne se charge pas. */
function ProchainCC({ maintenant }: { maintenant: number }) {
  const [ccs, setCcs] = useState<CC[] | null>(null);
  useEffect(() => {
    api.GET("/evaluations/moi").then(({ data }) => data && setCcs(data)).catch(() => undefined);
  }, []);
  if (!ccs) return null;
  const ouvert = ccs.find((c) => Date.parse(c.ouverture) <= maintenant && maintenant < Date.parse(c.fermeture));
  const cc = ouvert ?? ccs.find((c) => Date.parse(c.ouverture) > maintenant);
  return (
    <section className="m-carte m-cc a-cc" aria-labelledby="cc-titre">
      <div className="m-carte__tete">
        <h2 id="cc-titre">{ouvert ? "CC ouvert" : "Prochain CC"}</h2>
        <Link className="m-lien" to="/cc" aria-label="Tous les contrôles continus">
          Tous les CC
          <CaretRight weight="bold" aria-hidden="true" />
        </Link>
      </div>
      {cc ? (
        <>
          <h3>{cc.titre}</h3>
          <p className="m-sec">
            {cc.ec_intitule}. {cc.nb_questions} questions en {cc.duree_min} minutes,{" "}
            {ouvert ? `à rendre avant ${heure(cc.fermeture)}.` : `ouvre ${quand(cc.ouverture).toLowerCase()}.`}
          </p>
          {ouvert && (
            <Link className="m-btn m-btn--trait" to="/cc">
              {cc.tentative_en_cours ? "Reprendre ma copie" : "Aller au CC"}
            </Link>
          )}
        </>
      ) : (
        <p className="m-sec">Aucun CC programmé pour l'instant.</p>
      )}
    </section>
  );
}

/** Étudiant : part des séances validées (règle des 85 %), comme sur la page Présences. */
function Assiduite() {
  const [lignes, setLignes] = useState<Presence[] | null>(null);
  useEffect(() => {
    api.GET("/presences/moi").then(({ data }) => data && setLignes(data)).catch(() => undefined);
  }, []);
  if (!lignes) return null;
  const ok = lignes.filter((l) => l.statut === "present" || l.statut === "en_retard").length;
  const taux = lignes.length ? Math.round((ok / lignes.length) * 100) : 0;
  return (
    <section className="m-carte m-presence" aria-labelledby="presence-titre">
      <div className="m-carte__tete">
        <h2 id="presence-titre">Présence</h2>
        <Link className="m-lien" to="/presences" aria-label="Détail de mes présences">
          Détail
          <CaretRight weight="bold" aria-hidden="true" />
        </Link>
      </div>
      {lignes.length === 0 ? (
        <p className="m-sec">Vos présences apparaîtront ici après votre premier cours.</p>
      ) : (
        <>
          <p className="a-chiffre">
            <strong className="num">
              {taux}
              <small>&nbsp;%</small>
            </strong>
            <span className="m-sec">
              {ok} {ok > 1 ? "séances validées" : "séance validée"} sur {lignes.length}
            </span>
          </p>
          <div className="m-jauge" role="img" aria-label={`${taux} % des séances validées`}>
            <span className="m-jauge__plein" style={{ inlineSize: `${taux}%` }} />
          </div>
          <p className="m-sec a-note">Une séance est validée dès 85&nbsp;% du cours suivi.</p>
        </>
      )}
    </section>
  );
}
