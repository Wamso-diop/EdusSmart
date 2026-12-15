import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router";
import {
  BookmarkSimple,
  CaretLeft,
  CaretRight,
  CheckCircle,
  Clock,
  CloudSlash,
  SquaresFour,
  WarningCircle,
  X,
} from "@phosphor-icons/react";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import { heure } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import "@/styles/composants.css";
import "@/prototypes/cc.css";
import "./cc.css";

type Copie = components["schemas"]["Copie"];
type Question = components["schemas"]["QuestionCopie"];
type Valeur = Question["reponse"];

const LETTRES = "ABCDEFGHIJ".split("");
const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const SAISIE_MS = 800; // on attend une pause dans la frappe avant d'envoyer
const RELANCE_MS = 10_000; // hors connexion : nouvel essai toutes les 10 s

const vide = (v: Valeur | undefined) => v === null || v === undefined || v === "" || (Array.isArray(v) && v.length === 0);
const mmss = (ms: number) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  const h = Math.floor(s / 3600);
  const m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
  const r = String(s % 60).padStart(2, "0");
  return h ? `${h}:${m}:${r}` : `${m}:${r}`;
};
const TYPE: Record<Question["type"], string> = {
  qcm_unique: "Une seule réponse",
  vrai_faux: "Vrai ou faux",
  qcm_multiple: "Plusieurs réponses possibles",
  courte_texte: "Réponse courte",
  courte_nombre: "Réponse numérique",
  redigee: "Réponse rédigée",
};

/** Passage d'un CC (SPEC F7) : mode concentré, chaque réponse enregistrée aussitôt, minuteur du serveur. */
export default function Passage() {
  const id = Number(useParams().id);
  const [copie, setCopie] = useState<Copie | null>(null);
  const [refus, setRefus] = useState<string | null>(null);
  const [reponses, setReponses] = useState<Record<number, Valeur>>({});
  const [courante, setCourante] = useState(0);
  const [marquees, setMarquees] = useState<number[]>([]);
  const [attente, setAttente] = useState(false); // des réponses n'ont pas encore atteint le serveur
  const [erreur, setErreur] = useState<string | null>(null);
  const [remiseA, setRemiseA] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);
  const [maintenant, setMaintenant] = useState(() => Date.now());
  const [ecart, setEcart] = useState(0); // heure du serveur - heure du téléphone
  const file = useRef(new Map<number, Valeur>()); // réponses à envoyer, la plus récente par question
  const minuteries = useRef(new Map<number, number>());
  const remise = useRef<HTMLDialogElement>(null);
  const grille = useRef<HTMLDialogElement>(null);
  const tid = copie?.tentative_id;

  // Ouvre la copie, ou reprend celle en cours (après une coupure, le même ordre et les mêmes réponses).
  useEffect(() => {
    api
      .POST("/evaluations/{evaluation_id}/tentatives", { params: { path: { evaluation_id: id } } })
      .then(({ data, error }) => {
        if (!data) return setRefus(messageErreur(error));
        setEcart(Date.parse(data.maintenant) - Date.now());
        setCopie(data);
        setReponses(Object.fromEntries(data.questions.map((q) => [q.id, q.reponse])));
        if (data.statut === "rendue") setRemiseA(data.fermeture);
      })
      .catch(() => setRefus(HORS_LIGNE));
  }, [id]);

  useEffect(() => {
    const t = setInterval(() => setMaintenant(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);

  /** Envoie la file ; ce qui échoue faute de réseau reste dans la file et sera renvoyé. */
  const vider = useCallback(async () => {
    if (!tid) return true;
    for (const [qid, valeur] of [...file.current]) {
      try {
        const { error, response } = await api.PUT("/tentatives/{tentative_id}/reponses/{question_id}", {
          params: { path: { tentative_id: tid, question_id: qid } },
          body: { valeur },
        });
        if (file.current.get(qid) === valeur) file.current.delete(qid);
        if (response.status === 409) {
          setRemiseA(new Date().toISOString()); // temps écoulé : copie remise par le serveur
          return false;
        }
        if (error) setErreur(messageErreur(error));
      } catch {
        setAttente(true);
        return false;
      }
    }
    setAttente(file.current.size > 0);
    return file.current.size === 0;
  }, [tid]);

  useEffect(() => {
    const relance = () => void (file.current.size && vider());
    const t = setInterval(relance, RELANCE_MS);
    window.addEventListener("online", relance);
    return () => {
      clearInterval(t);
      window.removeEventListener("online", relance);
    };
  }, [vider]);

  // Quitter la page ou l'application pendant le CC est signalé à l'enseignant (SPEC F7).
  useEffect(() => {
    if (!tid || remiseA) return;
    const vu = () => {
      if (document.visibilityState === "hidden")
        void api.POST("/tentatives/{tentative_id}/sortie", { params: { path: { tentative_id: tid } } }).catch(() => {});
    };
    document.addEventListener("visibilitychange", vu);
    return () => document.removeEventListener("visibilitychange", vu);
  }, [tid, remiseA]);

  const repondre = (q: Question, valeur: Valeur, differe = false) => {
    setReponses((r) => ({ ...r, [q.id]: valeur }));
    file.current.set(q.id, vide(valeur) ? null : valeur);
    setAttente(true);
    clearTimeout(minuteries.current.get(q.id));
    if (differe) minuteries.current.set(q.id, window.setTimeout(() => void vider(), SAISIE_MS));
    else void vider();
  };

  const remettre = useCallback(async () => {
    if (!tid) return;
    setEnvoi(true);
    setErreur(null);
    try {
      if (!(await vider()) && file.current.size) {
        setErreur("Vos dernières réponses n'ont pas pu être envoyées. Vérifiez la connexion puis réessayez.");
        return;
      }
      const { data, error, response } = await api.POST("/tentatives/{tentative_id}/rendre", { params: { path: { tentative_id: tid } } });
      if (data) setRemiseA(data.fin ?? new Date().toISOString());
      else if (response.status === 409) setRemiseA(new Date().toISOString());
      else setErreur(messageErreur(error));
      remise.current?.close();
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
    }
  }, [tid, vider]);

  const restant = copie ? Date.parse(copie.fermeture) - (maintenant + ecart) : 1;
  const termine = copie !== null && restant <= 0 && !remiseA;
  // Fin du créneau : on envoie ce qui reste et on remet la copie (le serveur la remet de toute façon).
  useEffect(() => {
    if (!termine || envoi) return;
    const t = setTimeout(() => void remettre(), 0);
    return () => clearTimeout(t);
  }, [termine, envoi, remettre]);

  const q = copie?.questions[courante];
  const nbQ = copie?.questions.length ?? 0;
  const etatDe = (i: number, qid: number) => (i === courante ? "courante" : vide(reponses[qid]) ? "vide" : "repondue");
  const repondues = copie?.questions.filter((x) => !vide(reponses[x.id])).length ?? 0;
  const sansReponse = copie?.questions.map((x, i) => (vide(reponses[x.id]) ? i + 1 : 0)).filter(Boolean) ?? [];
  const avecChoix = q && ["qcm_unique", "vrai_faux", "qcm_multiple"].includes(q.type);

  const basculer = useCallback(
    (question: Question, choixId: number) => {
      if (question.type === "qcm_multiple") {
        const actuel = (reponses[question.id] as number[] | null) ?? [];
        repondre(question, actuel.includes(choixId) ? actuel.filter((x) => x !== choixId) : [...actuel, choixId]);
      } else repondre(question, choixId);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [reponses, tid],
  );

  // Touches A, B, C… quand le focus est dans les réponses et qu'aucune fenêtre n'est ouverte (WCAG 2.1.4).
  useEffect(() => {
    if (!q || !avecChoix) return;
    const touche = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || !(e.target as HTMLElement).closest(".q-choix") || document.querySelector("dialog[open]")) return;
      const i = LETTRES.indexOf(e.key.toUpperCase());
      if (i >= 0 && i < q.choix.length) basculer(q, q.choix[i].id);
    };
    window.addEventListener("keydown", touche);
    return () => window.removeEventListener("keydown", touche);
  }, [q, avecChoix, basculer]);

  if (refus)
    return (
      <Fin titre="Impossible d'ouvrir ce CC">
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {refus}
        </p>
      </Fin>
    );
  if (remiseA)
    return (
      <Fin titre="Copie remise">
        <p className="cc-succes" role="status">
          <CheckCircle weight="fill" aria-hidden="true" />
          {copie?.titre} : votre copie est enregistrée ({heure(remiseA)}).
        </p>
        <p className="m-sec">Votre note apparaîtra quand l'enseignant aura publié les résultats.</p>
      </Fin>
    );
  if (!copie || !q) return <p className="m-sec cc-chargement">Ouverture de votre copie…</p>;

  const total = copie.duree_min * 60_000;
  const minuteur = (
    <p className="q-minuteur" role="timer" aria-label={`Temps restant : ${mmss(restant)}`}>
      <Clock weight="bold" aria-hidden="true" />
      {mmss(restant)}
    </p>
  );
  const aller = (i: number) => {
    setCourante(i);
    grille.current?.close();
    window.scrollTo({ top: 0 });
  };
  const navigateur = (
    <div className="q-nav">
      <p className="q-compte">
        {repondues} réponse{repondues > 1 ? "s" : ""} <span>sur {nbQ} questions</span>
      </p>
      <ol className="q-grille">
        {copie.questions.map((x, i) => {
          const etat = etatDe(i, x.id);
          const marquee = marquees.includes(x.id);
          const detail = [etat === "courante" ? "en cours" : etat === "repondue" ? "répondue" : "sans réponse", marquee ? "à revoir" : ""]
            .filter(Boolean)
            .join(", ");
          return (
            <li key={x.id}>
              <button
                className="q-case"
                data-etat={etat}
                data-marquee={marquee || undefined}
                aria-current={etat === "courante" ? "step" : undefined}
                aria-label={`Question ${i + 1}, ${detail}`}
                onClick={() => aller(i)}
              >
                {i + 1}
              </button>
            </li>
          );
        })}
      </ol>
      <ul className="q-legende">
        <li data-etat="repondue">Répondue</li>
        <li data-etat="vide">Sans réponse</li>
        <li data-etat="marquee">À revoir</li>
      </ul>
      <button className="m-btn m-btn--trait q-remettre" onClick={() => { grille.current?.close(); remise.current?.showModal(); }}>
        Remettre ma copie
      </button>
    </div>
  );
  const valeur = reponses[q.id];

  return (
    <div className="proto q-page" data-maquette>
      <header className="q-barre">
        <div className="q-barre__titre">
          <LogoEduSmart withName={false} />
          <div>
            <p className="q-cc">{copie.titre}</p>
            <p className="m-sec q-enregistre" data-attente={attente || undefined} aria-live="polite">
              {attente ? <CloudSlash weight="bold" aria-hidden="true" /> : <CheckCircle weight="fill" aria-hidden="true" />}
              {attente ? "En attente du réseau" : "Réponses enregistrées"}
            </p>
          </div>
        </div>
        <div className="q-barre__minuteur">{minuteur}</div>
      </header>

      <p className="sr-only">{repondues} questions répondues sur {nbQ}</p>
      <ol className="q-segments" aria-hidden="true" style={{ gridTemplateColumns: `repeat(${nbQ}, 1fr)` }}>
        {copie.questions.map((x, i) => <li key={x.id} data-etat={etatDe(i, x.id)} />)}
      </ol>

      {attente && !navigator.onLine && (
        <p className="q-reseau" role="status">
          <CloudSlash weight="bold" aria-hidden="true" />
          Connexion perdue. Continuez à répondre : vos réponses seront envoyées dès le retour du réseau, et le minuteur
          continue de tourner.
        </p>
      )}
      {erreur && (
        <p className="q-reseau" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}

      <div className="q-cadre">
        <main className="q-copie">
          <div className="q-tete">
            <div>
              <h1>
                Question {courante + 1} <span>sur {nbQ}</span>
              </h1>
              <p className="m-sec">
                {TYPE[q.type]}, {q.points.toLocaleString("fr-FR")} point{q.points > 1 ? "s" : ""}
              </p>
            </div>
            <button
              className="q-marquer"
              aria-pressed={marquees.includes(q.id)}
              onClick={() => setMarquees((m) => (m.includes(q.id) ? m.filter((x) => x !== q.id) : [...m, q.id]))}
            >
              <BookmarkSimple weight={marquees.includes(q.id) ? "fill" : "regular"} aria-hidden="true" />
              <span>{marquees.includes(q.id) ? "Marquée" : "Y revenir"}</span>
            </button>
          </div>

          <p className="q-enonce cc-enonce-copie" id="enonce">{q.enonce}</p>

          {avecChoix ? (
            <fieldset className="q-choix" aria-describedby="enonce">
              <legend className="sr-only">{TYPE[q.type]}</legend>
              {q.choix.map((c, i) => {
                const coche = q.type === "qcm_multiple" ? ((valeur as number[] | null) ?? []).includes(c.id) : valeur === c.id;
                return (
                  <label key={c.id} className="q-option">
                    <input type={q.type === "qcm_multiple" ? "checkbox" : "radio"} name={`q-${q.id}`} checked={coche} onChange={() => basculer(q, c.id)} />
                    <span className="q-option__lettre" aria-hidden="true">{LETTRES[i]}</span>
                    <span className="q-option__texte">{c.texte}</span>
                    <CheckCircle className="q-option__coche" weight="fill" aria-hidden="true" />
                  </label>
                );
              })}
            </fieldset>
          ) : (
            <div className="q-redaction">
              <label htmlFor={`r-${q.id}`} className="sr-only">Votre réponse</label>
              {q.type === "redigee" ? (
                <textarea
                  id={`r-${q.id}`}
                  rows={9}
                  maxLength={10_000}
                  aria-describedby="enonce"
                  value={(valeur as string | null) ?? ""}
                  onChange={(e) => repondre(q, e.target.value, true)}
                />
              ) : (
                <input
                  id={`r-${q.id}`}
                  className="cc-courte"
                  inputMode={q.type === "courte_nombre" ? "decimal" : "text"}
                  autoComplete="off"
                  maxLength={200}
                  aria-describedby="enonce"
                  value={(valeur as string | null) ?? ""}
                  onChange={(e) => repondre(q, e.target.value, true)}
                />
              )}
              <p className="m-sec">{attente ? "Enregistrement…" : vide(valeur) ? "Pas encore de réponse" : "Réponse enregistrée"}</p>
            </div>
          )}

          <nav className="q-pied" aria-label="Navigation entre les questions">
            <button className="m-btn m-btn--trait q-precedente" disabled={courante === 0} onClick={() => aller(courante - 1)}>
              <CaretLeft weight="bold" aria-hidden="true" />
              <span className="q-court">Précédente</span>
            </button>
            <button className="m-btn m-btn--trait q-grille-btn" onClick={() => grille.current?.showModal()}>
              <SquaresFour aria-hidden="true" />
              Questions
            </button>
            <p className="q-astuce">{avecChoix ? `Dans les réponses, touches A à ${LETTRES[q.choix.length - 1]}` : ""}</p>
            {courante < nbQ - 1 ? (
              <button className="m-btn m-btn--encre q-suivante" onClick={() => aller(courante + 1)}>
                Suivante
                <CaretRight weight="bold" aria-hidden="true" />
              </button>
            ) : (
              <button className="m-btn m-btn--encre q-suivante" onClick={() => remise.current?.showModal()}>
                Remettre
              </button>
            )}
          </nav>
        </main>

        <aside className="q-rail" aria-label="Temps et questions">
          <section className="q-temps" aria-label="Temps restant">
            <p className="q-temps__chiffre">{mmss(restant)}</p>
            <p className="q-temps__texte">restantes sur {copie.duree_min} minutes</p>
            <div className="q-temps__jauge" aria-hidden="true">
              <span style={{ inlineSize: `${Math.min(100, Math.max(0, (restant / total) * 100))}%` }} />
            </div>
          </section>
          <section className="q-panneau" aria-label="Toutes les questions">{navigateur}</section>
          <p className="q-onglet">Quitter cette page ou changer d'application est signalé à l'enseignant.</p>
        </aside>
      </div>

      <dialog ref={grille} className="q-feuille" aria-label="Toutes les questions">
        <div className="q-feuille__tete">
          <p>Toutes les questions</p>
          <button className="m-icone-btn" aria-label="Fermer" onClick={() => grille.current?.close()}>
            <X aria-hidden="true" />
          </button>
        </div>
        {navigateur}
        <p className="q-onglet">Quitter cette page ou changer d'application est signalé à l'enseignant.</p>
      </dialog>

      <dialog ref={remise} className="q-dialogue" aria-labelledby="remise-titre">
        <h2 id="remise-titre">Remettre votre copie ?</h2>
        <p>
          {sansReponse.length === 0
            ? "Vous avez répondu à toutes les questions."
            : `${sansReponse.length === 1 ? "Une question est" : `${sansReponse.length} questions sont`} sans réponse : ${sansReponse.join(", ")}.`}{" "}
          Une fois la copie remise, vous ne pourrez plus modifier vos réponses.
        </p>
        <div className="q-dialogue__actions">
          <button className="m-btn m-btn--trait" onClick={() => remise.current?.close()}>Revenir aux questions</button>
          <button className="m-btn m-btn--encre" disabled={envoi} onClick={() => void remettre()}>
            {envoi ? "Remise…" : "Remettre ma copie"}
          </button>
        </div>
      </dialog>
    </div>
  );
}

/** Écran de sortie (copie remise ou CC inaccessible), toujours avec un chemin de retour. */
function Fin({ titre, children }: { titre: string; children: React.ReactNode }) {
  return (
    <div className="proto q-page" data-maquette>
      <header className="q-barre">
        <div className="q-barre__titre">
          <LogoEduSmart />
        </div>
      </header>
      <main className="q-cadre cc-fin">
        <section className="q-copie">
          <h1 className="cc-fin__titre">{titre}</h1>
          {children}
          <Link className="m-btn m-btn--encre" to="/cc">Retour à mes CC</Link>
        </section>
      </main>
    </div>
  );
}
