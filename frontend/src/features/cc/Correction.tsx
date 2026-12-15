import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { CaretLeft, CheckCircle, Megaphone, PencilSimpleLine, WarningCircle, XCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import { heure, jourDe } from "@/features/seances/semaine";
import { HORS_LIGNE, quand, TYPES_QUESTION } from "./commun";
import { Histogramme } from "./Histogramme";
import "./cc.css";

type Tableau = components["schemas"]["Tableau"];
type Stats = components["schemas"]["Statistiques"];
type CopieResume = components["schemas"]["CopieResume"];
type Copie = components["schemas"]["CopieCorrigee"];
type QuestionC = components["schemas"]["QuestionCorrigee"];

const fr = (n: number) => n.toLocaleString("fr-FR");
// « à 08 h 32 » aujourd'hui, sinon « lundi 14 décembre à 08 h 32 ».
const remiseLe = (iso: string) =>
  jourDe(new Date(iso)) === jourDe(new Date()) ? `à ${heure(iso)}` : quand(iso).toLowerCase();
const pts = (n: number) => `${fr(n)} pt${n > 1 ? "s" : ""}`;

/** Enseignant : les copies d'un CC, leur correction et la publication des résultats (SPEC F7, F8). */
export default function Correction() {
  const id = Number(useParams().id);
  const [tab, setTab] = useState<Tableau | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [copie, setCopie] = useState<Copie | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);
  const detail = useRef<HTMLElement>(null);
  const [vu, setVu] = useState(() => Date.now()); // heure du dernier chargement

  const charger = useCallback(
    () =>
      Promise.all([
        api.GET("/evaluations/{evaluation_id}/statistiques", { params: { path: { evaluation_id: id } } }).then(({ data }) => data && setStats(data)),
        api.GET("/evaluations/{evaluation_id}/copies", { params: { path: { evaluation_id: id } } })
        .then(({ data, error }) => {
          setVu(Date.now());
          if (data) setTab(data);
          else setErreur(messageErreur(error));
        }),
      ]).catch(() => setErreur(HORS_LIGNE)),
    [id],
  );
  useEffect(() => {
    void charger();
  }, [charger]);

  const ouvrir = async (c: CopieResume) => {
    setErreur(null);
    try {
      const { data, error } = await api.GET("/tentatives/{tentative_id}/correction", { params: { path: { tentative_id: c.tentative_id } } });
      if (!data) return setErreur(messageErreur(error));
      setCopie(data);
      requestAnimationFrame(() => detail.current?.scrollIntoView({ block: "start" }));
    } catch {
      setErreur(HORS_LIGNE);
    }
  };

  const publier = async () => {
    if (!tab || !window.confirm("Publier les résultats ? Chaque étudiant verra sa note ; les notes ne pourront plus être modifiées.")) return;
    setEnvoi(true);
    setErreur(null);
    try {
      const { error } = await api.POST("/evaluations/{evaluation_id}/publier-resultats", { params: { path: { evaluation_id: id } } });
      if (error) setErreur(messageErreur(error));
      await charger();
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
    }
  };

  const e = tab?.evaluation;
  const remises = tab?.copies.filter((c) => c.statut === "rendue") ?? [];
  const aCorriger = tab?.copies.reduce((t, c) => t + c.a_corriger, 0) ?? 0;
  const ferme = e ? vu >= Date.parse(e.fermeture) : false;
  const enCours = tab?.copies.filter((c) => c.statut === "en_cours").length ?? 0;
  const prochaine = tab?.copies.find((c) => c.a_corriger > 0 && c.tentative_id !== copie?.tentative_id);
  const notes = remises.map((c) => c.note ?? 0);
  const moyenne = notes.length ? notes.reduce((a, b) => a + b, 0) / notes.length : null;

  return (
    <Coquille actif="Évaluations" role="enseignant">
      <Link to="/evaluations" className="r-retour">
        <CaretLeft weight="bold" aria-hidden="true" /> Évaluations
      </Link>
      <div className="m-salut">
        <h1>{e?.titre ?? "Copies"}</h1>
        {e && (
          <p>
            {quand(e.ouverture)}, {e.duree_min} min, pour {e.classes.join(", ")}. Noté sur {fr(e.total)}.
          </p>
        )}
      </div>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {!tab && !erreur && <p className="m-sec">Chargement des copies…</p>}

      {tab && e && (
        <div className="m-grille">
          <div className="m-col">
            <section className="m-seance" aria-labelledby="bilan-titre">
              <div className="m-seance__principal">
                <p className="m-seance__etat" aria-live="polite">
                  {tab.publie_resultats ? <CheckCircle weight="fill" aria-hidden="true" /> : <PencilSimpleLine weight="bold" aria-hidden="true" />}
                  {tab.publie_resultats
                    ? "Résultats publiés"
                    : !ferme
                      ? `Ouvert jusqu'à ${heure(e.fermeture)}${enCours ? `, ${enCours} en train de composer` : ""}`
                      : aCorriger
                        ? `${aCorriger} réponse${aCorriger > 1 ? "s" : ""} rédigée${aCorriger > 1 ? "s" : ""} à noter`
                        : "Toutes les copies sont notées"}
                </p>
                <h2 id="bilan-titre">
                  {remises.length} copie{remises.length > 1 ? "s" : ""} remise{remises.length > 1 ? "s" : ""} sur {tab.inscrits} étudiant{tab.inscrits > 1 ? "s" : ""}
                </h2>
                <p className="m-seance__meta">
                  {moyenne === null ? "Pas encore de note." : `Moyenne${tab.publie_resultats ? "" : " provisoire"} : ${fr(Math.round(moyenne * 100) / 100)} sur ${fr(e.total)}.`}
                </p>
                <div className="m-seance__actions">
                  {!tab.publie_resultats && prochaine && (
                    <button className="m-btn m-btn--cyan" onClick={() => void ouvrir(prochaine)}>
                      <PencilSimpleLine weight="bold" aria-hidden="true" /> Corriger la copie suivante
                    </button>
                  )}
                  {!tab.publie_resultats && ferme && aCorriger === 0 && remises.length > 0 && (
                    <button className="m-btn m-btn--cyan" disabled={envoi} onClick={() => void publier()}>
                      <Megaphone weight="bold" aria-hidden="true" /> {envoi ? "Publication…" : "Publier les résultats"}
                    </button>
                  )}
                </div>
              </div>
            </section>

            {stats && stats.effectif > 0 && <StatsCC s={stats} publie={tab.publie_resultats} />}
            {copie && <DetailCopie ref={detail} copie={copie} figee={tab.publie_resultats} onNote={(c) => { setCopie(c); void charger(); }} />}
          </div>

          <div className="m-col">
            <section className="m-carte cc-carte" aria-labelledby="copies-titre">
              <div className="m-carte__tete">
                <h2 id="copies-titre">Copies</h2>
              </div>
              {tab.copies.length === 0 ? (
                <p className="m-sec">Aucune copie pour l'instant.</p>
              ) : (
                <ul className="cc-liste">
                  {tab.copies.map((c) => (
                    <li key={c.tentative_id} className="cc-ligne cc-ligne--copie">
                      <button className="cc-copie" aria-current={c.tentative_id === copie?.tentative_id || undefined} onClick={() => void ouvrir(c)}>
                        <span className="m-ec">{c.etudiant}</span>
                        <span className="m-sec">
                          {c.matricule ? `${c.matricule}. ` : ""}
                          {c.statut === "en_cours" ? "Compose en ce moment" : `Remise ${remiseLe(c.fin ?? c.debut)}`}
                          {c.sorties ? `. A quitté la page ${c.sorties} fois` : ""}
                        </span>
                      </button>
                      {c.a_corriger && c.statut !== "en_cours" ? (
                        <span className="cc-etat cc-etat--noter">
                          <PencilSimpleLine weight="bold" aria-hidden="true" />
                          {c.a_corriger} à noter
                        </span>
                      ) : (
                        <span className="cc-note">{c.statut === "en_cours" ? "—" : `${fr(c.note ?? 0)} / ${fr(e.total)}`}</span>
                      )}
                    </li>
                  ))}
                </ul>
              )}
              {tab.sans_copie.length > 0 && (
                <details className="cc-absents">
                  <summary>{tab.sans_copie.length} étudiant{tab.sans_copie.length > 1 ? "s" : ""} sans copie</summary>
                  <p className="m-sec">{tab.sans_copie.join(", ")}.</p>
                </details>
              )}
            </section>
          </div>
        </div>
      )}
    </Coquille>
  );
}

/** Statistiques sur les notes retenues (meilleure copie de chaque étudiant). */
function StatsCC({ s, publie }: { s: Stats; publie: boolean }) {
  return (
    <section className="m-carte cc-detail r-repartition" aria-labelledby="stats-titre">
      <div className="m-carte__tete">
        <h2 id="stats-titre">Statistiques{publie ? "" : " provisoires"}</h2>
      </div>
      <dl className="cc-reperes cc-reperes--4">
        {([["Moyenne", s.moyenne], ["Médiane", s.mediane], ["Meilleure", s.meilleure], ["Plus basse", s.plus_basse]] as const).map(([t, v]) => (
          <div key={t}>
            <dt>{t}</dt>
            <dd>{v === null ? "—" : fr(v)}</dd>
          </div>
        ))}
      </dl>
      <p className="m-sec cc-stats-note">{s.effectif} note{s.effectif > 1 ? "s" : ""} sur {fr(s.total)}, une par étudiant (sa meilleure copie).</p>
      <Histogramme repartition={s.repartition} total={s.total} moyenne={s.moyenne} />
      <h3 className="cc-sous-titre">Réussite par question</h3>
      <ul className="r-chap">
        {s.questions.map((q, i) => (
          <li key={q.id}>
            <div className="r-chap__ligne">
              <span className="cc-resume"><span className="cc-num">Q{i + 1}</span> {q.enonce}</span>
              <span className="r-chap__pts">{q.reussite === null ? "—" : `${Math.round(q.reussite * 100)} %`}</span>
            </div>
            <span className="m-jauge" aria-hidden="true">
              <span className="m-jauge__plein" style={{ inlineSize: `${(q.reussite ?? 0) * 100}%` }} />
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function DetailCopie({ ref, copie, figee, onNote }: { ref: React.Ref<HTMLElement>; copie: Copie; figee: boolean; onNote: (c: Copie) => void }) {
  return (
    <section ref={ref} className="m-carte cc-detail" aria-labelledby="copie-titre" tabIndex={-1}>
      <div className="m-carte__tete">
        <h2 id="copie-titre">Copie de {copie.etudiant}</h2>
        <span className="cc-note">
          {copie.statut === "en_cours" ? "En cours" : `${fr(copie.note ?? 0)} / ${fr(copie.total)}`}
        </span>
      </div>
      {copie.sorties > 0 && (
        <p className="k-message k-message--erreur">
          <WarningCircle weight="fill" aria-hidden="true" />A quitté la page du CC {copie.sorties} fois pendant l'épreuve.
        </p>
      )}
      {copie.statut === "en_cours" && <p className="m-sec">L'étudiant compose encore : vous pourrez noter après la remise.</p>}
      <ol className="cc-corrige">
        {copie.questions.map((q, i) => (
          <QuestionCorrigee key={`${copie.tentative_id}-${q.id}`} n={i + 1} q={q} tentative={copie.tentative_id} modifiable={!figee && copie.statut === "rendue"} onNote={onNote} />
        ))}
      </ol>
    </section>
  );
}

function QuestionCorrigee({ n, q, tentative, modifiable, onNote }: { n: number; q: QuestionC; tentative: number; modifiable: boolean; onNote: (c: Copie) => void }) {
  const [saisie, setSaisie] = useState(q.points === null ? "" : fr(q.points));
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);
  const choisis = q.type === "qcm_multiple" ? ((q.reponse as number[] | null) ?? []) : [q.reponse];
  const aNoter = q.points === null;

  const enregistrer = async (ev: FormEvent) => {
    ev.preventDefault();
    const points = Number(saisie.replace(",", "."));
    if (saisie.trim() === "" || Number.isNaN(points)) return setErreur("Saisissez une note.");
    setEnvoi(true);
    setErreur(null);
    try {
      const { data, error } = await api.PUT("/tentatives/{tentative_id}/reponses/{question_id}/note", {
        params: { path: { tentative_id: tentative, question_id: q.id } },
        body: { points },
      });
      if (!data) return setErreur(messageErreur(error));
      onNote(data);
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <li className="cc-q" data-a-noter={aNoter || undefined}>
      <div className="cc-q__tete">
        <p className="m-sec">
          <span className="cc-num">Q{n}</span> {TYPES_QUESTION[q.type]}
        </p>
        <p className="cc-note">{aNoter ? "À noter" : `${fr(q.points ?? 0)} / ${fr(q.max)}`}</p>
      </div>
      <p className="cc-enonce">{q.enonce}</p>

      {q.choix.length > 0 ? (
        <ul className="cc-choix">
          {q.choix.map((c) => {
            const coche = choisis.includes(c.id);
            return (
              <li key={c.id} className={c.correct ? "cc-choix--juste" : undefined}>
                {coche ? (
                  c.correct ? <CheckCircle weight="fill" aria-hidden="true" /> : <XCircle weight="fill" className="cc-faux" aria-hidden="true" />
                ) : (
                  <span className="cc-puce" aria-hidden="true" />
                )}
                {c.texte}
                <span className="sr-only">
                  {coche ? ", cochée" : ""}
                  {c.correct ? ", bonne réponse" : ""}
                </span>
              </li>
            );
          })}
        </ul>
      ) : (
        <>
          <p className={q.type === "redigee" ? "cc-reponse cc-reponse--longue" : "cc-reponse"}>
            {typeof q.reponse === "string" && q.reponse.trim() ? q.reponse : <span className="m-sec">Pas de réponse.</span>}
          </p>
          {q.attendus.length > 0 && (
            <p className="m-sec">
              Attendu : {q.attendus.join(" ou ")}
              {q.tolerance ? ` (à ${fr(q.tolerance)} près)` : ""}
            </p>
          )}
        </>
      )}

      {modifiable && (
        <form className="cc-noter" onSubmit={enregistrer} noValidate>
          <label>
            <span>{aNoter ? "Votre note" : "Corriger la note"}</span>
            <input className="c-liste" inputMode="decimal" value={saisie} onChange={(e) => setSaisie(e.target.value)} aria-describedby={`max-${q.id}`} />
            <span className="m-sec" id={`max-${q.id}`}>sur {pts(q.max)}</span>
          </label>
          <button className={`m-btn ${aNoter ? "m-btn--encre" : "m-btn--trait"}`} disabled={envoi}>{envoi ? "Envoi…" : aNoter ? "Valider" : "Modifier"}</button>
          {erreur && <p className="k-message k-message--erreur" role="alert">{erreur}</p>}
        </form>
      )}
      {!aNoter && q.valide_par_enseignant && <p className="m-sec">Note posée par vous.</p>}
    </li>
  );
}
