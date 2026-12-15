import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { CaretLeft, CaretRight, ChartBar, CheckCircle, SealCheck, WarningCircle, XCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import { Coquille } from "@/prototypes/Coquille";
import { HORS_LIGNE, quand, TYPES_QUESTION } from "./commun";
import { Histogramme } from "./Histogramme";
import "./cc.css";

type MonResultat = components["schemas"]["MonResultat"];
type Resultat = components["schemas"]["Resultat"];
type QuestionR = components["schemas"]["QuestionResultat"];

const fr = (n: number) => n.toLocaleString("fr-FR", { maximumFractionDigits: 2 });

/** Étudiant : la liste de ses résultats publiés (note retenue = meilleure copie). */
export function MesResultats() {
  const [liste, setListe] = useState<MonResultat[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  useEffect(() => {
    api
      .GET("/resultats/moi")
      .then(({ data, error }) => (data ? setListe(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, []);
  const dernier = liste?.[0];

  return (
    <Coquille actif="Résultats">
      <div className="m-salut">
        <h1>Résultats</h1>
        <p>Les notes de vos CC, dès que l'enseignant les publie. Avec plusieurs tentatives, la meilleure compte.</p>
      </div>
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {!liste && !erreur && <p className="m-sec">Chargement de vos résultats…</p>}
      {liste?.length === 0 && (
        <section className="m-seance" aria-labelledby="vide-titre">
          <div className="m-seance__principal">
            <p className="m-seance__etat">
              <ChartBar weight="bold" aria-hidden="true" /> Rien de publié
            </p>
            <h2 id="vide-titre">Pas encore de résultat</h2>
            <p className="m-seance__meta">Vos notes apparaissent ici dès que l'enseignant publie les résultats d'un CC.</p>
          </div>
        </section>
      )}
      {dernier && liste && (
        <div className="m-grille">
          <div className="m-col">
            <section className="m-seance" aria-labelledby="dernier-titre">
              <div className="m-seance__principal">
                <p className="m-seance__etat">
                  <SealCheck weight="fill" aria-hidden="true" /> Dernier résultat publié
                </p>
                <h2 id="dernier-titre">{dernier.titre}</h2>
                <p className="r-dernier">
                  <span className="r-dernier__note">
                    {dernier.note === null ? "—" : fr(dernier.note)}
                    <small>/{fr(dernier.total)}</small>
                  </span>
                  <span className="m-seance__meta">
                    {dernier.note === null ? "Pas de copie remise." : dernier.ec_intitule}
                    {dernier.moyenne !== null && (
                      <>
                        <br />
                        Moyenne de la classe : {fr(dernier.moyenne)}
                      </>
                    )}
                  </span>
                </p>
                <div className="m-seance__actions">
                  <Link className="m-btn m-btn--cyan" to={`/resultats/${dernier.evaluation_id}`}>Voir le détail et la correction</Link>
                </div>
              </div>
            </section>
          </div>
          <div className="m-col">
            <section className="m-carte cc-carte" aria-labelledby="tous-titre">
              <div className="m-carte__tete">
                <h2 id="tous-titre">Tous les résultats</h2>
              </div>
              <ul className="r-liste">
                {liste.map((r) => (
                  <li key={r.evaluation_id}>
                    <Link to={`/resultats/${r.evaluation_id}`}>
                      <span className="r-liste__texte">
                        {r.titre}
                        <span className="m-sec">{r.ec_intitule}, {quand(r.ouverture).toLowerCase()}</span>
                      </span>
                      <span className="r-liste__note">
                        {r.note === null ? "—" : fr(r.note)}
                        <small>/{fr(r.total)}</small>
                      </span>
                      <CaretRight weight="bold" aria-hidden="true" />
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      )}
    </Coquille>
  );
}

/** Étudiant : résultat d'un CC (maquette validée), avec le corrigé de sa meilleure copie. */
export function ResultatCC() {
  const id = Number(useParams().id);
  const [r, setR] = useState<Resultat | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  useEffect(() => {
    api
      .GET("/resultats/{evaluation_id}", { params: { path: { evaluation_id: id } } })
      .then(({ data, error }) => (data ? setR(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, [id]);

  const s = r?.stats;
  const chapitres = Object.values(
    (r?.questions ?? []).reduce<Record<string, { nom: string; obtenu: number; max: number }>>((acc, q) => {
      const nom = q.chapitre ?? "Autres questions";
      acc[nom] ??= { nom, obtenu: 0, max: 0 };
      acc[nom].obtenu += q.points;
      acc[nom].max += q.max;
      return acc;
    }, {}),
  );
  const aRevoir = (r?.questions ?? []).map((q, i) => ({ q, n: i + 1 })).filter(({ q }) => q.points < q.max);

  return (
    <Coquille actif="Résultats">
      <Link className="r-retour" to="/resultats">
        <CaretLeft weight="bold" aria-hidden="true" />
        Tous les résultats
      </Link>
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {!r && !erreur && <p className="m-sec">Chargement du résultat…</p>}
      {r && s && (
        <>
          <div className="m-salut">
            <h1>{r.titre}</h1>
            <p>
              {r.ec_code}, {r.ec_intitule}. CC du {quand(r.ouverture).toLowerCase()}.
            </p>
          </div>
          <div className="r-grille">
            <div className="m-col">
              <section className="r-note" aria-labelledby="note-titre">
                <h2 id="note-titre" className="sr-only">Votre note</h2>
                <div className="r-note__haut">
                  <div>
                    <p className="r-note__chiffre">
                      {r.note === null ? "—" : fr(r.note)}
                      <small>/{fr(s.total)}</small>
                    </p>
                    <p className="r-note__valide">
                      {r.note === null ? "Pas de copie remise pour ce CC" : `Note validée par ${r.valide_par}`}
                    </p>
                  </div>
                  {r.note !== null && <Cachet />}
                </div>
                <dl className="r-stats">
                  <div>
                    <dt>Position</dt>
                    <dd>
                      {r.rang ? (
                        <>
                          {r.rang}
                          <sup>{r.rang === 1 ? "re" : "e"}</sup> sur {s.effectif}
                        </>
                      ) : (
                        "—"
                      )}
                    </dd>
                  </div>
                  <div>
                    <dt>Moyenne</dt>
                    <dd>{s.moyenne === null ? "—" : fr(s.moyenne)}</dd>
                  </div>
                  <div>
                    <dt>Meilleure</dt>
                    <dd>{s.meilleure === null ? "—" : fr(s.meilleure)}</dd>
                  </div>
                </dl>
              </section>

              <section className="m-carte r-repartition" aria-labelledby="rep-titre">
                <div className="m-carte__tete">
                  <h2 id="rep-titre">Notes de la classe</h2>
                </div>
                <p className="m-sec">
                  Nombre d'étudiants par tranche de {fr(s.total / 10)} point{s.total / 10 > 1 ? "s" : ""}.{r.note !== null && ` Votre tranche est marquée «\u00a0Vous\u00a0».`}
                </p>
                <Histogramme repartition={s.repartition} total={s.total} moyenne={s.moyenne} note={r.note} />
              </section>

              {chapitres.length > 1 && (
                <section className="m-carte r-chapitres" aria-labelledby="chap-titre">
                  <div className="m-carte__tete">
                    <h2 id="chap-titre">Par chapitre</h2>
                  </div>
                  <ul className="r-chap">
                    {chapitres.map((c) => (
                      <li key={c.nom}>
                        <div className="r-chap__ligne">
                          <span>{c.nom}</span>
                          <span className="r-chap__pts">
                            {fr(c.obtenu)} <small>/ {fr(c.max)}</small>
                          </span>
                        </div>
                        <span className="m-jauge" aria-hidden="true">
                          <span className="m-jauge__plein" style={{ inlineSize: `${(c.obtenu / c.max) * 100}%` }} />
                        </span>
                      </li>
                    ))}
                  </ul>
                </section>
              )}
            </div>

            <div className="m-col">
              {aRevoir.length > 0 && (
                <section className="m-carte r-revoir" aria-labelledby="revoir-titre">
                  <div className="m-carte__tete">
                    <h2 id="revoir-titre">Questions à revoir</h2>
                  </div>
                  <ul className="r-liste">
                    {aRevoir.map(({ q, n }) => (
                      <li key={q.id}>
                        <a href={`#q-${q.id}`} aria-label={`Question ${n}, ${fr(q.points)} point${q.points > 1 ? "s" : ""} sur ${fr(q.max)}`}>
                          <span className="cc-num">Q{n}</span>
                          <span className="cc-resume">{q.enonce}</span>
                          <span className="r-liste__pts">
                            {fr(q.points)}/{fr(q.max)}
                          </span>
                        </a>
                      </li>
                    ))}
                  </ul>
                </section>
              )}
              {r.questions.length > 0 && (
                <section className="m-carte cc-detail" aria-labelledby="corrige-titre">
                  <div className="m-carte__tete">
                    <h2 id="corrige-titre">Votre copie corrigée</h2>
                  </div>
                  <ol className="cc-corrige">
                    {r.questions.map((q, i) => <Corrige key={q.id} q={q} n={i + 1} />)}
                  </ol>
                </section>
              )}
            </div>
          </div>
        </>
      )}
    </Coquille>
  );
}

function Corrige({ q, n }: { q: QuestionR; n: number }) {
  const choisis = q.type === "qcm_multiple" ? ((q.reponse as number[] | null) ?? []) : [q.reponse];
  return (
    <li className="cc-q" id={`q-${q.id}`} tabIndex={-1}>
      <div className="cc-q__tete">
        <p className="m-sec">
          <span className="cc-num">Q{n}</span> {TYPES_QUESTION[q.type]}
          {q.chapitre ? `, ${q.chapitre}` : ""}
        </p>
        <p className="cc-note">
          {fr(q.points)} / {fr(q.max)}
        </p>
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
                  {coche ? ", votre choix" : ""}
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
              Réponse attendue : {q.attendus.join(" ou ")}
              {q.tolerance ? ` (à ${fr(q.tolerance)} près)` : ""}
            </p>
          )}
        </>
      )}
    </li>
  );
}

/** Cachet de l'école posé sur la note validée (maquette c-resultat). Décoratif. */
function Cachet() {
  return (
    <span className="r-cachet" aria-hidden="true">
      <svg viewBox="0 0 120 120">
        <defs>
          <path id="r-cercle" d="M60 60 m-47 0 a47 47 0 1 1 94 0 a47 47 0 1 1 -94 0" />
        </defs>
        <circle cx="60" cy="60" r="58" fill="none" stroke="currentColor" strokeWidth="2.5" />
        <circle cx="60" cy="60" r="38" fill="var(--logo-fond)" stroke="currentColor" strokeWidth="0.8" />
        <text className="r-cachet__texte">
          <textPath href="#r-cercle" textLength="290" lengthAdjust="spacing">
            École nationale supérieure polytechnique, Douala
          </textPath>
        </text>
      </svg>
      <LogoEduSmart withName={false} />
    </span>
  );
}
