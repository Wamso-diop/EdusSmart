import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  Broadcast,
  CaretUp,
  ChatCircle,
  CheckCircle,
  DownloadSimple,
  FilePdf,
  Hand,
  HandsClapping,
  Microphone,
  MicrophoneSlash,
  PaperPlaneRight,
  PhoneDisconnect,
  Question,
  Smiley,
  ThumbsUp,
  Users,
  VideoCamera,
  VideoCameraSlash,
  type Icon,
} from "@phosphor-icons/react";
import { CameroonFlag } from "@/components/CameroonFlag";
import "./base.css";
import "./maquette.css";
import "./salle.css";
import { etudiant, profil, salle as s } from "./data";

type Section = "questions" | "discussion" | "participants" | "supports";
const sections: { id: Section; label: string; icone: Icon }[] = [
  { id: "questions", label: "Questions", icone: Question },
  { id: "discussion", label: "Discussion", icone: ChatCircle },
  { id: "participants", label: "Participants", icone: Users },
  { id: "supports", label: "Supports", icone: FilePdf },
];
const humeurs = ["Clair", "À moitié", "Pas du tout"];
const reactions = [
  { label: "D'accord", icone: ThumbsUp },
  { label: "Bravo", icone: HandsClapping },
  { label: "Plus fort, svp", icone: Microphone },
];
const questionEnDirect = s.questions[0];

// Maquette : ?etat=verification|sondage|video-hs|main|reactions ; ?section=discussion|participants|supports.
// Les commandes micro, caméra et main levée pilotent l'iframe Jitsi (toggleAudio, toggleVideo, toggleRaiseHand).
export default function Salle() {
  const q = new URLSearchParams(location.search);
  const etat = q.get("etat");
  const [section, setSection] = useState<Section>(
    sections.find((x) => x.id === q.get("section"))?.id ?? "questions",
  );
  const [humeur, setHumeur] = useState<number | null>(0);
  const [votes, setVotes] = useState(
    () => new Set(s.questions.filter((x) => x.votee).map((x) => x.id)),
  );
  const [verif, setVerif] = useState(etat === "verification");
  const [micro, setMicro] = useState(false);
  const [camera, setCamera] = useState(false);
  const [main, setMain] = useState(etat === "main");
  const [menuReactions, setMenuReactions] = useState(etat === "reactions");
  const verifBtn = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (verif) verifBtn.current?.focus();
  }, [verif]);

  const voter = (id: number) =>
    setVotes((v) => {
      const n = new Set(v);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  const envoyer = (e: FormEvent) => e.preventDefault();

  return (
    <div className="proto s-page" data-maquette>
      <CameroonFlag />
      <header className="s-barre">
        <div className="s-barre__titre">
          <h1>{s.intitule}</h1>
          <p className="m-sec">
            {s.type} avec {s.enseignant}
          </p>
        </div>
        <p className="s-direct">
          <Broadcast weight="bold" aria-hidden="true" />
          <span>
            En direct{" "}
            <span className="s-direct__depuis">depuis {s.debutReel}</span>
          </span>
        </p>
        <p className="s-nombre">
          <Users aria-hidden="true" />
          {s.participants}
          <span className="sr-only"> participants</span>
        </p>
      </header>

      <div className="s-cadre">
        <div className="s-principal">
          <div className="s-scene">
            {etat === "video-hs" ? (
              <div className="s-scene__panne" role="status">
                <VideoCameraSlash aria-hidden="true" />
                <p className="s-scene__titre">La vidéo ne se charge pas</p>
                <p>
                  Le cours continue : la discussion, les questions et les
                  supports restent disponibles, et votre présence est comptée
                  tant que cette page reste affichée et que vous répondez aux
                  vérifications « Je suis là ».
                </p>
                <button className="m-btn m-btn--cyan">
                  Recharger la vidéo
                </button>
              </div>
            ) : (
              <div className="s-scene__video" role="region" aria-label="Vidéo du cours">
                <span className="s-scene__avatar" aria-hidden="true">
                  T
                </span>
                <p className="s-scene__nom">{s.enseignant}</p>
                <div
                  className="s-moi"
                  role="img"
                  aria-label="Votre vignette, caméra coupée"
                >
                  <span className="m-avatar" aria-hidden="true">
                    {etudiant.initiales}
                  </span>
                  <span className="s-moi__nom">
                    Vous
                    {!micro && (
                      <MicrophoneSlash weight="fill" aria-hidden="true" />
                    )}
                    {main && (
                      <Hand weight="fill" data-main aria-hidden="true" />
                    )}
                  </span>
                </div>
                {main && (
                  <p className="s-main-annonce" role="status">
                    <Hand weight="fill" aria-hidden="true" />
                    Main levée. {s.enseignant} vous donnera la parole.
                  </p>
                )}
              </div>
            )}
          </div>

          {etat !== "video-hs" && (
            <p className="s-direct-question" role="status">
              <span className="s-direct-question__qui">
                {s.enseignant} répond à la question de {questionEnDirect.auteur}
              </span>
              {questionEnDirect.texte}
            </p>
          )}

          <div
            className="s-commandes"
            role="group"
            aria-label="Commandes du cours"
          >
            <div className="s-commandes__groupe">
              <Commande
                court="Micro"
                actif={micro}
                coupe={!micro}
                icone={micro ? Microphone : MicrophoneSlash}
                onClick={() => setMicro(!micro)}
              />
              <Commande
                court="Caméra"
                actif={camera}
                coupe={!camera}
                icone={camera ? VideoCamera : VideoCameraSlash}
                onClick={() => setCamera(!camera)}
              />
              <Commande
                court="Main"
                actif={main}
                accent
                icone={Hand}
                onClick={() => setMain(!main)}
              />
              <div className="s-reagir">
                <Commande
                  court="Réagir"
                  actif={menuReactions}
                  icone={Smiley}
                  onClick={() => setMenuReactions(!menuReactions)}
                  expanded={menuReactions}
                />
                {menuReactions && (
                  <div
                    className="s-reagir__menu"
                    role="group"
                    aria-label="Réactions"
                    onKeyDown={(e) => e.key === "Escape" && setMenuReactions(false)}
                  >
                    {reactions.map(({ label, icone: Icone }) => (
                      <button
                        key={label}
                        onClick={() => setMenuReactions(false)}
                      >
                        <Icone weight="fill" aria-hidden="true" />
                        {label}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div
              className="s-humeur"
              role="group"
              aria-labelledby="humeur-titre"
            >
              <span id="humeur-titre">Vous suivez ?</span>
              <div className="s-humeur__choix">
                {humeurs.map((h, i) => (
                  <button
                    key={h}
                    aria-pressed={humeur === i}
                    onClick={() => setHumeur(humeur === i ? null : i)}
                  >
                    {h}
                  </button>
                ))}
              </div>
            </div>

            <a className="s-quitter" href="#">
              <PhoneDisconnect weight="fill" aria-hidden="true" />
              <span>Quitter</span>
            </a>
          </div>
        </div>

        <aside className="s-panneau" aria-label="Panneau du cours">
          {etat === "sondage" && (
            <section className="s-sondage" aria-labelledby="sondage-titre">
              <p className="s-sondage__tete">
                <span id="sondage-titre">Sondage de {s.enseignant}</span>
                <span className="s-sondage__temps">{s.sondage.resteSec} s</span>
              </p>
              <p className="s-sondage__question">{s.sondage.question}</p>
              <div
                className="s-sondage__choix"
                role="group"
                aria-labelledby="sondage-titre"
              >
                {s.sondage.choix.map((c) => (
                  <button key={c}>{c}</button>
                ))}
              </div>
            </section>
          )}

          <nav className="s-sections" aria-label="Sections du panneau">
            {sections.map(({ id, label, icone: Icone }) => (
              <button
                key={id}
                aria-pressed={section === id}
                onClick={() => setSection(id)}
              >
                <Icone
                  weight={section === id ? "fill" : "regular"}
                  aria-hidden="true"
                />
                {label}
              </button>
            ))}
          </nav>

          <div className="s-contenu">
            {section === "questions" && (
              <ul className="s-questions">
                {[...s.questions]
                  .sort((a, b) => b.votes - a.votes)
                  .map((x) => {
                    const total =
                      x.votes + (votes.has(x.id) ? 1 : 0) - (x.votee ? 1 : 0);
                    return (
                      <li key={x.id} data-repondue={x.repondue || undefined}>
                        <button
                          className="s-vote"
                          aria-pressed={votes.has(x.id)}
                          aria-label={`Soutenir cette question, ${total} soutiens`}
                          onClick={() => voter(x.id)}
                        >
                          <CaretUp weight="bold" aria-hidden="true" />
                          {total}
                        </button>
                        <div>
                          <p>{x.texte}</p>
                          <p className="m-sec">
                            {x.auteur}
                            {x.repondue && (
                              <span className="s-repondue">
                                <CheckCircle weight="fill" aria-hidden="true" />
                                Répondue à l'oral
                              </span>
                            )}
                          </p>
                        </div>
                      </li>
                    );
                  })}
              </ul>
            )}
            {section === "discussion" && (
              <ul className="s-messages">
                {s.discussion.map((m) => (
                  <li
                    key={m.heure + m.auteur}
                    data-enseignant={m.enseignant || undefined}
                  >
                    <p className="s-messages__tete">
                      <span>{m.auteur}</span>
                      <time>{m.heure}</time>
                    </p>
                    <p>{m.texte}</p>
                  </li>
                ))}
              </ul>
            )}
            {section === "participants" && (
              <div className="s-participants">
                <p className="m-sec">
                  {s.participants} personnes dans la salle
                </p>
                <ul>
                  <li>
                    <span className="m-avatar" aria-hidden="true">
                      T
                    </span>
                    {s.enseignant}
                    <span className="m-sec">Enseignant</span>
                  </li>
                  <li>
                    <span className="m-avatar" aria-hidden="true">
                      {etudiant.initiales}
                    </span>
                    {profil.nom}
                    <span className="m-sec">Vous</span>
                  </li>
                  {["Brice Mbarga", "Linda Etoa", "Paul Nkoulou"].map((n) => (
                    <li key={n}>
                      <span className="m-avatar" aria-hidden="true">
                        {n
                          .split(" ")
                          .map((x) => x[0])
                          .join("")}
                      </span>
                      {n}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {section === "supports" && (
              <ul className="s-supports">
                {s.supports.map((f) => (
                  <li key={f.nom}>
                    <a href="#">
                      <span className="m-pastille" aria-hidden="true">
                        <FilePdf weight="fill" />
                      </span>
                      <span>
                        {f.nom}
                        <span className="m-sec">
                          {f.format}, {f.taille}
                        </span>
                      </span>
                      <DownloadSimple aria-hidden="true" />
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {(section === "questions" || section === "discussion") && (
            <form className="s-saisie" onSubmit={envoyer}>
              <label htmlFor="saisie" className="sr-only">
                {section === "questions"
                  ? "Poser une question"
                  : "Écrire un message"}
              </label>
              <input
                id="saisie"
                placeholder={
                  section === "questions"
                    ? "Poser une question à l'enseignant"
                    : "Écrire à la classe"
                }
              />
              <button className="s-envoyer" aria-label="Envoyer">
                <PaperPlaneRight weight="fill" aria-hidden="true" />
              </button>
            </form>
          )}
        </aside>
      </div>

      {verif && (
        <div
          className="s-verif"
          role="alertdialog"
          aria-labelledby="verif-titre"
          aria-describedby="verif-texte"
        >
          <div>
            <p id="verif-titre" className="s-verif__titre">
              Toujours là ?
            </p>
            <p id="verif-texte">
              Confirmez dans les 60 secondes pour que ce temps compte dans votre
              présence.
            </p>
          </div>
          <p className="s-verif__temps">
            47 s<span className="sr-only"> restantes</span>
          </p>
          <button
            ref={verifBtn}
            className="m-btn m-btn--cyan"
            onClick={() => setVerif(false)}
          >
            Je suis là
          </button>
        </div>
      )}
    </div>
  );
}

function Commande({
  court,
  icone: Icone,
  actif,
  coupe,
  accent,
  expanded,
  onClick,
}: {
  court: string;
  icone: Icon;
  actif: boolean;
  coupe?: boolean;
  accent?: boolean;
  expanded?: boolean;
  onClick: () => void;
}) {
  return (
    <button
      className="s-commande"
      data-actif={actif || undefined}
      data-coupe={coupe || undefined}
      data-accent={accent || undefined}
      aria-pressed={expanded === undefined ? actif : undefined}
      aria-expanded={expanded}
      onClick={onClick}
    >
      <span className="s-commande__rond">
        <Icone weight={actif ? "fill" : "regular"} aria-hidden="true" />
      </span>
      <span className="s-commande__nom">
        {court}
      </span>
    </button>
  );
}
