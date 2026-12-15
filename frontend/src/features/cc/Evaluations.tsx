import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { CheckCircle, PencilSimpleLine, Plus, Trash, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import { ajouter, heure, jourDe } from "@/features/seances/semaine";
import { Bloc, Liste, Saisie, Segments } from "@/features/seances/formulaire";
import { HORS_LIGNE, jourBref, TYPES_QUESTION } from "./commun";
import "./cc.css";

type MonEC = components["schemas"]["MonEC"];
type Question = components["schemas"]["QuestionPublique"];
type CC = components["schemas"]["EvaluationPublique"];
type Classe = components["schemas"]["ClasseEnseignee"];
type TypeQ = Question["type"];

const fr = (n: number) => n.toLocaleString("fr-FR");

/** Enseignant : banque de questions de l'EC, création et publication des CC (SPEC F7). */
export default function Evaluations() {
  const [ecs, setEcs] = useState<MonEC[] | null>(null);
  const [ecId, setEcId] = useState<number | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [ccs, setCcs] = useState<CC[]>([]);
  const [classes, setClasses] = useState<Classe[]>([]);
  const [erreur, setErreur] = useState<string | null>(null);

  useEffect(() => {
    api
      .GET("/ecs/miens")
      .then(({ data, error }) => {
        if (!data) return setErreur(messageErreur(error));
        setEcs(data);
        setEcId(data[0]?.id ?? null);
      })
      .catch(() => setErreur(HORS_LIGNE));
  }, []);

  const charger = useCallback((ec: number) => {
    const path = { params: { path: { ec_id: ec } } };
    return Promise.all([
      api.GET("/ecs/{ec_id}/questions", path),
      api.GET("/ecs/{ec_id}/evaluations", path),
      api.GET("/ecs/{ec_id}/classes", path),
    ])
      .then(([q, e, c]) => {
        if (!q.data || !e.data || !c.data) return setErreur(messageErreur(q.error ?? e.error ?? c.error));
        setQuestions(q.data);
        setCcs(e.data);
        setClasses(c.data);
      })
      .catch(() => setErreur(HORS_LIGNE));
  }, []);

  useEffect(() => {
    if (ecId) void charger(ecId);
  }, [ecId, charger]);

  const ec = ecs?.find((e) => e.id === ecId);

  return (
    <Coquille actif="Évaluations" role="enseignant">
      <div className="m-salut">
        <h1>Évaluations</h1>
        <p>Vous composez vos CC à partir de la banque de questions de l'EC. Les étudiants les voient dès que vous les publiez.</p>
      </div>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {!ecs && !erreur && <p className="m-sec">Chargement de vos EC…</p>}
      {ecs?.length === 0 && (
        <p className="m-carte m-sec">Aucun EC pour l'instant : vous gérez les CC des EC où vous avez au moins une séance planifiée.</p>
      )}
      {ecs && ecs.length > 1 && (
        <div className="cc-ec">
          <Liste label="EC" value={ecId ?? ""} onChange={(v) => setEcId(Number(v))}>
            {ecs.map((e) => <option key={e.id} value={e.id}>{e.code}, {e.intitule}</option>)}
          </Liste>
        </div>
      )}

      {ec && (
        <div className="m-grille cc-grille">
          <div className="m-col">
            <ListeCC ccs={ccs} onPublie={() => void charger(ec.id)} />
            <NouveauCC key={ec.id} ecId={ec.id} questions={questions} classes={classes} onCree={() => void charger(ec.id)} />
          </div>
          <div className="m-col">
            <Banque ecId={ec.id} questions={questions} onChange={() => void charger(ec.id)} />
          </div>
        </div>
      )}
    </Coquille>
  );
}

function ListeCC({ ccs, onPublie }: { ccs: CC[]; onPublie: () => void }) {
  const [erreur, setErreur] = useState<string | null>(null);
  const publier = async (cc: CC) => {
    if (!window.confirm(`Publier « ${cc.titre} » ? Les étudiants de ${cc.classes.join(", ")} le verront ; il ne pourra plus être modifié.`)) return;
    setErreur(null);
    try {
      const { error } = await api.POST("/evaluations/{evaluation_id}/publier", { params: { path: { evaluation_id: cc.id } } });
      if (error) return setErreur(messageErreur(error));
      onPublie();
    } catch {
      setErreur(HORS_LIGNE);
    }
  };
  return (
    <section className="m-carte" aria-labelledby="cc-titre">
      <div className="m-carte__tete">
        <h2 id="cc-titre">Contrôles continus</h2>
      </div>
      {erreur && <p className="k-message k-message--erreur" role="alert">{erreur}</p>}
      {ccs.length === 0 ? (
        <p className="m-sec">Aucun CC dans cet EC. Créez le premier ci-dessous.</p>
      ) : (
        <ul className="cc-liste cc-liste--dates">
          {ccs.map((cc) => (
            <li key={cc.id} className="cc-ligne">
              <time dateTime={cc.ouverture}>
                {jourBref(cc.ouverture)}
                <span>{heure(cc.ouverture)}</span>
              </time>
              <div>
                <p className="m-ec">{cc.titre}</p>
                <p className="m-sec">
                  {cc.nb_questions} questions sur {fr(cc.total)} points en {cc.duree_min} min, pour {cc.classes.join(", ")}.
                </p>
                {cc.statut === "brouillon" ? (
                  <p className="cc-etat">
                    <PencilSimpleLine weight="bold" aria-hidden="true" /> Brouillon, invisible des étudiants
                  </p>
                ) : (
                  <p className="cc-etat">
                    <CheckCircle weight="fill" aria-hidden="true" /> Publié
                  </p>
                )}
              </div>
              {cc.statut === "brouillon" ? (
                <button className="m-btn m-btn--cyan cc-ligne__btn" onClick={() => void publier(cc)}>Publier</button>
              ) : (
                <Link className="m-btn m-btn--trait cc-ligne__btn" to={`/evaluations/${cc.id}`}>Copies</Link>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function NouveauCC({ ecId, questions, classes, onCree }: { ecId: number; questions: Question[]; classes: Classe[]; onCree: () => void }) {
  const [titre, setTitre] = useState("");
  const [date, setDate] = useState(() => ajouter(jourDe(new Date()), 1));
  const [debut, setDebut] = useState("08:00");
  const [duree, setDuree] = useState("45");
  const [decochees, setDecochees] = useState<number[]>([]); // toutes les classes cochées par défaut
  const [choixQuestions, setChoixQuestions] = useState<number[]>([]);
  const [tentatives, setTentatives] = useState(1);
  const [melange, setMelange] = useState(true);
  const [tirage, setTirage] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [succes, setSucces] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  const choixClasses = classes.map((c) => c.id).filter((id) => !decochees.includes(id));
  const basculer = (liste: number[], id: number) => (liste.includes(id) ? liste.filter((x) => x !== id) : [...liste, id]);
  const total = questions.filter((q) => choixQuestions.includes(q.id)).reduce((t, q) => t + q.bareme, 0);

  const soumettre = async (e: FormEvent) => {
    e.preventDefault();
    setErreur(null);
    setSucces(null);
    if (!titre.trim()) return setErreur("Donnez un titre au CC.");
    if (choixClasses.length === 0) return setErreur("Choisissez au moins une classe.");
    if (choixQuestions.length === 0) return setErreur("Choisissez au moins une question dans la banque.");
    setEnvoi(true);
    try {
      const { data, error } = await api.POST("/ecs/{ec_id}/evaluations", {
        params: { path: { ec_id: ecId } },
        body: {
          titre: titre.trim(),
          ouverture: `${date}T${debut}:00+01:00`, // heure de Douala (voir semaine.ts)
          duree_min: Number(duree),
          classes: choixClasses,
          questions: choixQuestions.map((id) => ({ question_id: id })),
          tentatives,
          melange,
          tirage_n: tirage ? Number(tirage) : null,
        },
      });
      if (!data) return setErreur(messageErreur(error));
      setSucces(`« ${data.titre} » est créé en brouillon. Publiez-le pour que les étudiants le voient.`);
      setTitre("");
      setChoixQuestions([]);
      setTirage("");
      onCree();
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <section className="m-carte" aria-labelledby="nouveau-titre">
      <div className="m-carte__tete">
        <h2 id="nouveau-titre">Nouveau CC</h2>
      </div>
      <form className="pl-form" onSubmit={soumettre} noValidate>
        <Bloc titre="Créneau">
          <Saisie label="Titre" value={titre} onChange={setTitre} maxLength={120} placeholder="CC1, chapitres 1 et 2" />
          <div className="pl-horaire">
            <Saisie label="Date d'ouverture" type="date" value={date} onChange={setDate} />
            <Saisie label="Heure" type="time" value={debut} onChange={setDebut} step={300} />
            <Saisie label="Durée (minutes)" type="number" inputMode="numeric" min={1} max={600} value={duree} onChange={setDuree} />
          </div>
        </Bloc>

        <Bloc titre="Classes">
          {classes.length === 0 ? (
            <p className="m-sec">Aucune classe : planifiez d'abord une séance de cet EC.</p>
          ) : (
            <div className="cc-choisir">
              {classes.map((c) => (
                <label key={c.id} className="cc-case">
                  <input type="checkbox" checked={choixClasses.includes(c.id)} onChange={() => setDecochees((l) => basculer(l, c.id))} />
                  <span>{c.libelle}</span>
                </label>
              ))}
            </div>
          )}
        </Bloc>

        <Bloc titre="Questions">
          {questions.length === 0 ? (
            <p className="m-sec">La banque est vide : ajoutez des questions dans la carte « Banque de questions ».</p>
          ) : (
            <>
              <div className="cc-choisir">
                {questions.map((q) => (
                  <label key={q.id} className="cc-case">
                    <input type="checkbox" checked={choixQuestions.includes(q.id)} onChange={() => setChoixQuestions((l) => basculer(l, q.id))} />
                    <span>
                      <span className="cc-enonce cc-resume">{q.enonce}</span>
                      <span className="m-sec">{TYPES_QUESTION[q.type]}{q.chapitre ? `, ${q.chapitre}` : ""}</span>
                    </span>
                    <span className="cc-pts">{fr(q.bareme)} pt{q.bareme > 1 ? "s" : ""}</span>
                  </label>
                ))}
                <p className="cc-total" aria-live="polite">
                  <span>{choixQuestions.length} question{choixQuestions.length > 1 ? "s" : ""} choisie{choixQuestions.length > 1 ? "s" : ""}</span>
                  <span className="cc-pts">{fr(total)} points</span>
                </p>
              </div>
            </>
          )}
        </Bloc>

        <Bloc titre="Réglages">
          <Segments label="Tentatives par étudiant" valeurs={[[1, "1"], [2, "2"], [3, "3"]]} choix={tentatives} onChoix={setTentatives} />
          <label className="cc-case">
            <input type="checkbox" checked={melange} onChange={(e) => setMelange(e.target.checked)} />
            Mélanger l'ordre des questions et des réponses pour chaque étudiant
          </label>
          <Saisie
            label="Tirer au sort N questions par étudiant (laisser vide pour toutes)"
            type="number"
            inputMode="numeric"
            min={1}
            max={choixQuestions.length || undefined}
            value={tirage}
            onChange={setTirage}
          />
        </Bloc>

        <div aria-live="assertive">
          {erreur && (
            <p className="k-message k-message--erreur" role="alert">
              <WarningCircle weight="fill" aria-hidden="true" />
              {erreur}
            </p>
          )}
          {succes && <p className="cc-succes" role="status"><CheckCircle weight="fill" aria-hidden="true" /> {succes}</p>}
        </div>
        <button className="m-btn m-btn--cyan cc-envoyer" type="submit" disabled={envoi}>
          {envoi ? "Création…" : "Créer le CC en brouillon"}
        </button>
      </form>
    </section>
  );
}

function Banque({ ecId, questions, onChange }: { ecId: number; questions: Question[]; onChange: () => void }) {
  const [ajout, setAjout] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const supprimer = async (q: Question) => {
    if (!window.confirm("Supprimer cette question de la banque ?")) return;
    setErreur(null);
    try {
      const { error } = await api.DELETE("/questions/{question_id}", { params: { path: { question_id: q.id } } });
      if (error) return setErreur(messageErreur(error));
      onChange();
    } catch {
      setErreur(HORS_LIGNE);
    }
  };
  return (
    <section className="m-carte" aria-labelledby="banque-titre">
      <div className="m-carte__tete">
        <h2 id="banque-titre">Banque de questions</h2>
        {!ajout && (
          <button className="m-lien cc-ajouter" onClick={() => setAjout(true)}>
            <Plus weight="bold" aria-hidden="true" /> Ajouter
          </button>
        )}
      </div>
      {ajout && <NouvelleQuestion ecId={ecId} onFin={(cree) => { setAjout(false); if (cree) onChange(); }} />}
      {erreur && <p className="k-message k-message--erreur" role="alert">{erreur}</p>}
      {questions.length === 0 && !ajout ? (
        <p className="m-sec">Aucune question. Ajoutez-en pour composer vos CC.</p>
      ) : (
        <ol className="cc-liste cc-banque">
          {questions.map((q, i) => (
            <li key={q.id} className="cc-ligne">
              <span className="cc-num" aria-hidden="true">Q{i + 1}</span>
              <div>
                <p className="m-sec cc-meta">
                  {TYPES_QUESTION[q.type]}, {fr(q.bareme)} pt{q.bareme > 1 ? "s" : ""}
                  {q.chapitre ? `, ${q.chapitre}` : ""}
                </p>
                <p className="cc-enonce">{q.enonce}</p>
                {q.choix.length > 0 && (
                  <ul className="cc-choix">
                    {q.choix.map((c) => (
                      <li key={c.id} className={c.correct ? "cc-choix--juste" : undefined}>
                        {c.correct ? <CheckCircle weight="fill" aria-label="Bonne réponse" /> : <span className="cc-puce" aria-hidden="true" />}
                        {c.texte}
                      </li>
                    ))}
                  </ul>
                )}
                {q.attendus.length > 0 && <p className="m-sec">Attendu : {q.attendus.join(" ou ")}{q.tolerance ? ` (à ${fr(q.tolerance)} près)` : ""}</p>}
              </div>
              <button className="m-icone-btn cc-ligne__btn" aria-label={`Supprimer la question : ${q.enonce.slice(0, 60)}`} onClick={() => void supprimer(q)}>
                <Trash aria-hidden="true" />
              </button>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

const AVEC_CHOIX: TypeQ[] = ["qcm_unique", "qcm_multiple", "vrai_faux"];

function NouvelleQuestion({ ecId, onFin }: { ecId: number; onFin: (cree: boolean) => void }) {
  const [type, setType] = useState<TypeQ>("qcm_unique");
  const [enonce, setEnonce] = useState("");
  const [bareme, setBareme] = useState("1");
  const [chapitre, setChapitre] = useState("");
  const [choix, setChoix] = useState([{ texte: "", correct: true }, { texte: "", correct: false }]);
  const [attendus, setAttendus] = useState("");
  const [tolerance, setTolerance] = useState("");
  const [negatifs, setNegatifs] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  const changerType = (t: TypeQ) => {
    setType(t);
    if (t === "vrai_faux") setChoix([{ texte: "Vrai", correct: true }, { texte: "Faux", correct: false }]);
    else if (type === "vrai_faux") setChoix([{ texte: "", correct: true }, { texte: "", correct: false }]);
  };
  const unique = type !== "qcm_multiple";
  const cocher = (i: number) =>
    setChoix((l) => l.map((c, j) => (unique ? { ...c, correct: i === j } : i === j ? { ...c, correct: !c.correct } : c)));

  const soumettre = async (e: FormEvent) => {
    e.preventDefault();
    setErreur(null);
    setEnvoi(true);
    try {
      const { data, error } = await api.POST("/ecs/{ec_id}/questions", {
        params: { path: { ec_id: ecId } },
        body: {
          type,
          enonce,
          bareme: Number(bareme.replace(",", ".")) || 1,
          chapitre: chapitre.trim() || null,
          difficulte: 2,
          negatifs,
          tolerance: tolerance ? Number(tolerance.replace(",", ".")) : null,
          choix: AVEC_CHOIX.includes(type) ? choix : [],
          attendus: attendus.split("\n").map((a) => a.trim()).filter(Boolean),
        },
      });
      if (!data) return setErreur(messageErreur(error));
      onFin(true);
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <form className="pl-form cc-nouvelle" onSubmit={soumettre} noValidate>
      <Liste label="Type" value={type} onChange={(v) => changerType(v as TypeQ)}>
        {Object.entries(TYPES_QUESTION).map(([t, texte]) => <option key={t} value={t}>{texte}</option>)}
      </Liste>
      <div className="pl-champ">
        <label htmlFor="q-enonce">Énoncé</label>
        <textarea id="q-enonce" className="c-liste cc-texte" rows={3} maxLength={4000} value={enonce} onChange={(e) => setEnonce(e.target.value)} />
      </div>

      {AVEC_CHOIX.includes(type) && (
        <fieldset className="pl-bloc">
          <legend className="pl-label">Propositions ({unique ? "cochez la bonne réponse" : "cochez les bonnes réponses"})</legend>
          {choix.map((c, i) => (
            <div key={i} className="cc-proposition">
              <input
                type={unique ? "radio" : "checkbox"}
                name="q-juste"
                checked={c.correct}
                onChange={() => cocher(i)}
                aria-label={`Proposition ${i + 1} juste`}
              />
              <input
                className="c-liste"
                value={c.texte}
                readOnly={type === "vrai_faux"}
                maxLength={1000}
                aria-label={`Proposition ${i + 1}`}
                onChange={(e) => setChoix((l) => l.map((x, j) => (j === i ? { ...x, texte: e.target.value } : x)))}
              />
              {type !== "vrai_faux" && choix.length > 2 && (
                <button type="button" className="m-icone-btn" aria-label={`Retirer la proposition ${i + 1}`} onClick={() => setChoix((l) => l.filter((_, j) => j !== i))}>
                  <Trash aria-hidden="true" />
                </button>
              )}
            </div>
          ))}
          {type !== "vrai_faux" && choix.length < 10 && (
            <button type="button" className="m-btn m-btn--trait" onClick={() => setChoix((l) => [...l, { texte: "", correct: false }])}>
              <Plus weight="bold" aria-hidden="true" /> Une proposition
            </button>
          )}
          {type === "qcm_multiple" && (
            <label className="cc-case">
              <input type="checkbox" checked={negatifs} onChange={(e) => setNegatifs(e.target.checked)} />
              Points négatifs pour chaque mauvaise case cochée
            </label>
          )}
        </fieldset>
      )}

      {(type === "courte_texte" || type === "courte_nombre") && (
        <div className="pl-champ">
          <label htmlFor="q-attendus">Réponses acceptées (une par ligne)</label>
          <textarea id="q-attendus" className="c-liste cc-texte" rows={2} value={attendus} onChange={(e) => setAttendus(e.target.value)} />
        </div>
      )}
      {type === "courte_nombre" && <Saisie label="Tolérance (écart accepté)" inputMode="decimal" value={tolerance} onChange={setTolerance} />}

      <div className="pl-horaire">
        <Saisie label="Barème (points)" inputMode="decimal" value={bareme} onChange={setBareme} />
        <Saisie label="Chapitre (facultatif)" value={chapitre} onChange={setChapitre} maxLength={120} />
      </div>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      <div className="cc-actions">
        <button type="button" className="m-btn m-btn--trait" onClick={() => onFin(false)}>Annuler</button>
        <button className="m-btn m-btn--cyan" type="submit" disabled={envoi}>{envoi ? "Ajout…" : "Ajouter à la banque"}</button>
      </div>
    </form>
  );
}
