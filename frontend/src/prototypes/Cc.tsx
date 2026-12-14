import { useEffect, useRef, useState } from "react";
import {
  BookmarkSimple,
  CaretLeft,
  CaretRight,
  CheckCircle,
  Clock,
  CloudSlash,
  SquaresFour,
  X,
} from "@phosphor-icons/react";
import { CameroonFlag } from "@/components/CameroonFlag";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import "./base.css";
import "./maquette.css";
import "./cc.css";
import { cc, passage, questionsCc } from "./data";

const LETTRES = ["A", "B", "C", "D", "E", "F"];
const numeros = Array.from({ length: passage.total }, (_, i) => i + 1);
const etatDe = (n: number) =>
  n === passage.courante ? "courante" : passage.repondues.includes(n) ? "repondue" : "vide";
const [mm, ss] = passage.restant.split(":").map(Number);
const restantPct = ((mm * 60 + ss) / (cc.duree * 60)) * 100;

// Maquette : ?q=unique|multiple|redigee ; ?etat=hors-ligne|remise|questions.
export default function Cc() {
  const q = new URLSearchParams(location.search);
  const type = (["unique", "multiple", "redigee"] as const).find((t) => t === q.get("q")) ?? "unique";
  const etat = q.get("etat");
  const horsLigne = etat === "hors-ligne";
  const question = questionsCc[type];
  const [choix, setChoix] = useState<number[]>(type === "multiple" ? [0, 1] : [1]);
  const repondues = passage.repondues.length + (choix.length > 0 ? 1 : 0);
  const [marquee, setMarquee] = useState(false);
  const remise = useRef<HTMLDialogElement>(null);
  const grille = useRef<HTMLDialogElement>(null);
  const sansReponse = numeros.filter((n) => etatDe(n) === "vide");

  useEffect(() => {
    if (etat === "remise") remise.current?.showModal();
    if (etat === "questions") grille.current?.showModal();
  }, [etat]);

  const basculer = (i: number) =>
    setChoix((c) => (type === "multiple" ? (c.includes(i) ? c.filter((x) => x !== i) : [...c, i]) : [i]));

  // Raccourcis A, B, C… actifs seulement quand le focus est dans les réponses et qu'aucune fenêtre n'est ouverte (WCAG 2.1.4).
  useEffect(() => {
    if (question.type === "redigee") return;
    const n = question.choix.length;
    const touche = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || !(e.target as HTMLElement).closest(".q-choix") || document.querySelector("dialog[open]")) return;
      const i = LETTRES.indexOf(e.key.toUpperCase());
      if (i >= 0 && i < n) basculer(i);
    };
    window.addEventListener("keydown", touche);
    return () => window.removeEventListener("keydown", touche);
  });

  const minuteur = (
    <p className="q-minuteur" role="timer" aria-label={`Temps restant : ${passage.restant}`}>
      <Clock weight="bold" aria-hidden="true" />
      {passage.restant}
    </p>
  );

  return (
    <div className="proto q-page" data-maquette>
      <CameroonFlag />
      <header className="q-barre">
        <div className="q-barre__titre">
          <LogoEduSmart withName={false} />
          <div>
            <p className="q-cc">{passage.intitule}</p>
            <p className="m-sec q-enregistre" data-attente={horsLigne || undefined}>
              {horsLigne ? (
                <CloudSlash weight="bold" aria-hidden="true" />
              ) : (
                <CheckCircle weight="fill" aria-hidden="true" />
              )}
              {horsLigne ? "En attente du réseau" : "Réponses enregistrées"}
            </p>
          </div>
        </div>
        <div className="q-barre__minuteur">{minuteur}</div>
      </header>

      <p className="sr-only">{repondues} questions répondues sur {passage.total}</p>
      <ol className="q-segments" aria-hidden="true">
        {numeros.map((n) => (
          <li key={n} data-etat={etatDe(n)} />
        ))}
      </ol>

      {horsLigne && (
        <p className="q-reseau" role="status">
          <CloudSlash weight="bold" aria-hidden="true" />
          Connexion perdue. Continuez à répondre : vos réponses seront envoyées dès le retour du réseau, et le
          minuteur continue de tourner.
        </p>
      )}

      <div className="q-cadre">
        <main className="q-copie">
          <div className="q-tete">
            <div>
              <h1>
                Question {passage.courante} <span>sur {passage.total}</span>
              </h1>
              <p className="m-sec">
                {question.type === "redigee"
                  ? "Réponse rédigée"
                  : question.type === "multiple"
                    ? "Plusieurs réponses possibles"
                    : "Une seule réponse"}
              </p>
            </div>
            <button className="q-marquer" aria-pressed={marquee} onClick={() => setMarquee((m) => !m)}>
              <BookmarkSimple weight={marquee ? "fill" : "regular"} aria-hidden="true" />
              <span>{marquee ? "Marquée" : "Y revenir"}</span>
            </button>
          </div>

          <p className="q-enonce" id="enonce">
            {question.enonce}
          </p>
          {"code" in question && question.code && <pre className="q-code">{question.code}</pre>}

          {question.type === "redigee" ? (
            <div className="q-redaction">
              <label htmlFor="reponse" className="sr-only">
                Votre réponse
              </label>
              <textarea
                id="reponse"
                rows={9}
                aria-describedby="enonce"
                defaultValue="Une jointure interne ne garde que les lignes qui ont une correspondance dans les deux tables. Une jointure externe gauche garde toutes les lignes de la table de gauche, même sans correspondance : les colonnes de droite valent alors NULL."
              />
              <p className="m-sec">Enregistrée il y a quelques secondes</p>
            </div>
          ) : (
            <fieldset className="q-choix" aria-describedby="enonce">
              <legend className="sr-only">
                {question.type === "multiple" ? "Plusieurs réponses possibles" : "Une seule réponse"}
              </legend>
              {question.choix.map((c, i) => (
                <label key={c} className="q-option">
                  <input
                    type={question.type === "multiple" ? "checkbox" : "radio"}
                    name="choix"
                    checked={choix.includes(i)}
                    onChange={() => basculer(i)}
                  />
                  <span className="q-option__lettre" aria-hidden="true">
                    {LETTRES[i]}
                  </span>
                  <span className="q-option__texte">{c}</span>
                  <CheckCircle className="q-option__coche" weight="fill" aria-hidden="true" />
                </label>
              ))}
            </fieldset>
          )}

          <nav className="q-pied" aria-label="Navigation entre les questions">
            <button className="m-btn q-btn-sec q-precedente">
              <CaretLeft weight="bold" aria-hidden="true" />
              <span className="q-court">Précédente</span>
            </button>
            <button className="m-btn q-btn-sec q-grille-btn" onClick={() => grille.current?.showModal()}>
              <SquaresFour aria-hidden="true" />
              Questions
            </button>
            <p className="q-astuce">
              {question.type === "redigee" ? "" : `Dans les réponses, touches A à ${LETTRES[question.choix.length - 1]}`}
            </p>
            <button className="m-btn m-btn--encre q-suivante">
              Suivante
              <CaretRight weight="bold" aria-hidden="true" />
            </button>
          </nav>
        </main>

        <aside className="q-rail" aria-label="Temps et questions">
          <section className="q-temps" aria-label="Temps restant">
            <p className="q-temps__chiffre">{passage.restant}</p>
            <p className="q-temps__texte">restantes sur {cc.duree} minutes</p>
            <div className="q-temps__jauge" aria-hidden="true">
              <span style={{ inlineSize: `${restantPct}%` }} />
            </div>
          </section>
          <section className="q-panneau" aria-label="Toutes les questions">
            <Navigateur repondues={repondues} onRemettre={() => remise.current?.showModal()} />
          </section>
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
        <Navigateur repondues={repondues} onRemettre={() => remise.current?.showModal()} />
        <p className="q-onglet">Quitter cette page ou changer d'application est signalé à l'enseignant.</p>
      </dialog>

      <dialog ref={remise} className="q-dialogue" aria-labelledby="remise-titre">
        <h2 id="remise-titre">Remettre votre copie ?</h2>
        <p>
          {sansReponse.length} questions sont sans réponse : {sansReponse.join(", ")}. Une fois la copie remise,
          vous ne pourrez plus modifier vos réponses.
        </p>
        <div className="q-dialogue__actions">
          <button className="m-btn q-btn-sec" onClick={() => remise.current?.close()}>
            Revenir aux questions
          </button>
          <button className="m-btn m-btn--encre">Remettre ma copie</button>
        </div>
      </dialog>
    </div>
  );
}

function Navigateur({ repondues, onRemettre }: { repondues: number; onRemettre: () => void }) {
  return (
    <div className="q-nav">
      <p className="q-compte">
        {repondues} réponses <span>sur {passage.total} questions</span>
      </p>
      <ol className="q-grille">
        {numeros.map((n) => {
          const etat = etatDe(n);
          const marquee = passage.marquees.includes(n);
          const detail = [
            etat === "courante" ? "en cours" : etat === "repondue" ? "répondue" : "sans réponse",
            marquee ? "à revoir" : "",
          ]
            .filter(Boolean)
            .join(", ");
          return (
            <li key={n}>
              <button
                className="q-case"
                data-etat={etat}
                data-marquee={marquee || undefined}
                aria-current={etat === "courante" ? "step" : undefined}
                aria-label={`Question ${n}, ${detail}`}
              >
                {n}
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
      <button className="m-btn q-btn-sec q-remettre" onClick={onRemettre}>
        Remettre ma copie
      </button>
    </div>
  );
}
