import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router";
import { JitsiMeeting } from "@jitsi/react-sdk";
import { Broadcast, CheckCircle, Microphone, MicrophoneSlash, Clock, PhoneDisconnect, QrCode, Stop, VideoCamera, VideoCameraSlash, WarningCircle, WifiSlash } from "@phosphor-icons/react";
import { heure } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import "@/styles/composants.css";
import "@/prototypes/salle.css";
import "@/features/seances/emploi.css";
import "./classe.css";
import { CodeQR } from "./CodeQR";
import { PanneauCours } from "./PanneauCours";
import { usePresence, type Liaison, type Niveau } from "./usePresence";
import { transcriptionPossible, useTranscription } from "./useTranscription";

type Salle = components["schemas"]["Salle"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const TYPES: Record<string, string> = { CM: "Cours magistral", TD: "Travaux dirigés", TP: "Travaux pratiques" };
const ATTENTE = 15_000; // la page regarde toutes les 15 s si la salle s'est ouverte
const VIDEO_MAX = 20_000; // au-delà, la vidéo est déclarée en panne : le reste du cours continue

/** Classe virtuelle (SPEC F4, F5) : salle Jitsi intégrée ; l'enseignant démarre et termine,
 * la présence de l'étudiant est mesurée tant que la page est ouverte. */
export default function ClasseVirtuelle() {
  const id = Number(useParams().id);
  const [salle, setSalle] = useState<Salle | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [terminee, setTerminee] = useState(false);

  const charger = useCallback(
    () =>
      api
        .GET("/seances/{seance_id}/salle", { params: { path: { seance_id: id } } })
        .then(({ data, error }) => (data ? (setSalle(data), setErreur(null)) : setErreur(messageErreur(error))))
        .catch(() => setErreur(HORS_LIGNE)),
    [id],
  );
  useEffect(() => {
    void charger();
  }, [charger]);
  // Salle pas encore ouverte : on regarde régulièrement (l'enseignant peut démarrer à tout moment).
  useEffect(() => {
    if (!salle || salle.salle || terminee || (salle.role === "etudiant" && salle.seance.mode === "salle")) return;
    const t = setInterval(() => void charger(), ATTENTE);
    return () => clearInterval(t);
  }, [salle, terminee, charger]);

  const etudiant = salle?.role === "etudiant";
  const ouverte = Boolean(salle?.salle) && !terminee;
  const presence = usePresence(id, etudiant && ouverte);
  const fini = terminee || presence.liaison === "fin" || salle?.seance.statut === "terminee";
  const s = salle?.seance;
  const enSalle = s?.mode === "salle";
  const enCours = s?.statut === "en_cours";

  return (
    <div className="proto s-page" data-maquette>
      <header className="s-barre">
        <div className="s-barre__titre">
          <h1>{s?.ec_intitule ?? "Classe virtuelle"}</h1>
          {s && <p className="m-sec">{TYPES[s.type] ?? s.type} avec {s.enseignant}</p>}
        </div>
        {s && (
          <p className="s-direct">
            {s.statut === "en_cours" && !fini ? <Broadcast weight="bold" aria-hidden="true" /> : <Clock aria-hidden="true" />}
            <span>
              {fini ? "Terminée" : s.statut === "en_cours" ? "En direct" : `Prévue à ${heure(s.debut)}`}
            </span>
          </p>
        )}
      </header>

      <div className="s-cadre cv-cadre">
      <main className="cv-corps">
        {erreur && (
          <p className="k-message k-message--erreur" role="alert">
            <WarningCircle weight="fill" aria-hidden="true" />
            {erreur}
          </p>
        )}
        {salle && (
          <div className="s-scene cv-scene">
            {fini ? (
              <Panneau icone={CheckCircle} titre="La séance est terminée">
                {etudiant
                  ? "Votre présence est calculée à partir du temps passé sur cette page. Vous la retrouverez dans vos présences."
                  : "Les présences des étudiants sont calculées et enregistrées."}
              </Panneau>
            ) : enSalle && !etudiant && enCours ? (
              <CodeQR seanceId={id} />
            ) : enSalle && etudiant ? (
              <Panneau icone={QrCode} titre="Séance en salle">
                Votre présence se signale en scannant, avec l'appareil photo de votre téléphone, le QR code que {s!.enseignant} affiche en salle{s!.salle ? ` (${s!.salle})` : ""}.
              </Panneau>
            ) : enSalle ? (
              <Panneau icone={QrCode} titre="Séance en salle">
                Démarrez la séance pour afficher le QR code de présence.
              </Panneau>
            ) : ouverte ? (
              <Video domaine={salle.domaine} salle={salle.salle!} nom={salle.nom_affiche} sujet={s!.ec_intitule} />
            ) : etudiant ? (
              <Panneau icone={Clock} titre="Le cours n'a pas encore commencé">
                La salle s'ouvre dès que {s!.enseignant} démarre la séance. Cette page se met à jour toute seule.
              </Panneau>
            ) : (
              <Panneau icone={Clock} titre="La salle n'est pas encore ouverte">
                Vous pourrez démarrer la séance 10 minutes avant {heure(s!.debut)}.
              </Panneau>
            )}
          </div>
        )}

        {salle && (
          <div className={etudiant ? "cv-bas" : "cv-bas cv-bas--enseignant"}>
            {etudiant && ouverte && !fini && <EtatPresence liaison={presence.liaison} />}
            {etudiant && ouverte && !fini && <Humeur onChoix={presence.dire} />}
            {!etudiant && !fini && <CommandesEnseignant salle={salle} onChange={charger} onFin={() => setTerminee(true)} />}
            <Link className="s-quitter cv-quitter" to="/">
              <PhoneDisconnect weight="fill" aria-hidden="true" />
              <span>Quitter</span>
            </Link>
          </div>
        )}
      </main>
      {salle && <PanneauCours seanceId={id} ouverte={!!enCours && !fini} active={!fini} enseignant={!etudiant} />}
      </div>

      {presence.verification && !fini && <JeSuisLa expire={presence.verification.expire} onConfirmer={presence.confirmer} />}
    </div>
  );
}

function Panneau({ icone: Icone, titre, children }: { icone: typeof Clock; titre: string; children: React.ReactNode }) {
  return (
    <div className="s-scene__panne" role="status">
      <Icone aria-hidden="true" />
      <p className="s-scene__titre">{titre}</p>
      <p>{children}</p>
    </div>
  );
}

const SansRoue = () => null; // la scène affiche déjà « Connexion à la vidéo du cours… »

/** L'iframe Jitsi ; si elle ne se charge pas, le cours continue sans vidéo (présence comprise). */
function Video({ domaine, salle, nom, sujet }: { domaine: string; salle: string; nom: string; sujet: string }) {
  const [prete, setPrete] = useState(false);
  const [panne, setPanne] = useState(false);
  const [essai, setEssai] = useState(0);
  useEffect(() => {
    if (prete) return;
    const t = setTimeout(() => setPanne(true), VIDEO_MAX);
    return () => clearTimeout(t);
  }, [prete, essai]);

  if (panne)
    return (
      <div className="s-scene__panne" role="status">
        <VideoCameraSlash aria-hidden="true" />
        <p className="s-scene__titre">La vidéo ne se charge pas</p>
        <p>Le cours continue : votre présence est comptée tant que cette page reste affichée et que vous répondez aux vérifications « Je suis là ».</p>
        <button className="m-btn m-btn--cyan" onClick={() => { setPanne(false); setPrete(false); setEssai((n) => n + 1); }}>
          Recharger la vidéo
        </button>
      </div>
    );
  return (
    <>
    {!prete && (
      <p className="cv-attente" role="status">
        <VideoCamera aria-hidden="true" />
        Connexion à la vidéo du cours…
      </p>
    )}
    <JitsiMeeting
      key={essai}
      domain={domaine}
      roomName={salle}
      lang="fr"
      spinner={SansRoue}
      userInfo={{ displayName: nom, email: "" }}
      configOverwrite={{
        prejoinConfig: { enabled: false }, // on entre directement : l'identité vient d'EduSmart
        disableDeepLinking: true,
        startWithVideoMuted: true, // économise la bande passante (réseau lent)
        subject: sujet,
        chromeExtensionBanner: null,
      }}
      onApiReady={() => setPrete(true)}
      getIFrameRef={(cadre) => {
        cadre.style.height = "100%";
        cadre.style.width = "100%";
        cadre.querySelector("iframe")?.setAttribute("title", "Vidéo du cours");
      }}
    />
    </>
  );
}

const ETATS: Record<Liaison, { texte: string; ok: boolean }> = {
  connexion: { texte: "Connexion à la salle…", ok: false },
  active: { texte: "Votre présence est comptée tant que cette page reste affichée.", ok: true },
  coupee: { texte: "Connexion perdue : nouvelle tentative dans quelques secondes. Ce temps n'est pas compté.", ok: false },
  fin: { texte: "La séance est terminée.", ok: true },
  refus: { texte: "Cette salle ne vous est pas ouverte. Revenez à l'accueil.", ok: false },
};

function EtatPresence({ liaison }: { liaison: Liaison }) {
  const e = ETATS[liaison];
  return (
    <p className={e.ok ? "cv-presence cv-presence--ok" : "cv-presence"} role="status">
      {e.ok ? <CheckCircle weight="fill" aria-hidden="true" /> : <WifiSlash aria-hidden="true" />}
      {e.texte}
    </p>
  );
}

function CommandesEnseignant({ salle, onChange, onFin }: { salle: Salle; onChange: () => Promise<unknown>; onFin: () => void }) {
  const confirmation = useRef<HTMLDialogElement>(null);
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const chemin = { params: { path: { seance_id: salle.seance.id } } };
  const agir = async (action: "demarrer" | "terminer") => {
    setEnvoi(true);
    setErreur(null);
    try {
      const { error, response } =
        action === "demarrer"
          ? await api.POST("/seances/{seance_id}/demarrer", chemin)
          : await api.POST("/seances/{seance_id}/terminer", chemin);
      if (!response.ok) return setErreur(messageErreur(error));
      if (action === "terminer") onFin();
      else await onChange();
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
      confirmation.current?.close();
    }
  };
  const enCours = salle.seance.statut === "en_cours";
  const qr = useRef<HTMLDialogElement>(null);
  return (
    <div className="cv-commandes">
      {enCours && salle.seance.mode === "hybride" && (
        <>
          <button className="m-btn m-btn--trait" onClick={() => qr.current?.showModal()}>
            <QrCode aria-hidden="true" /> Afficher le QR code de présence
          </button>
          <dialog ref={qr} className="e-dialogue cv-dialogue-qr" aria-label="QR code de présence">
            <div className="s-scene">
              <CodeQR seanceId={salle.seance.id} />
            </div>
            <button className="m-btn m-btn--trait" onClick={() => qr.current?.close()}>Fermer</button>
          </dialog>
        </>
      )}
      {enCours && <Thermometre seanceId={salle.seance.id} />}
      {enCours && <Transcription seanceId={salle.seance.id} />}
      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {enCours ? (
        <button className="m-btn m-btn--encre" onClick={() => confirmation.current?.showModal()}>
          <Stop weight="fill" aria-hidden="true" /> Terminer la séance
        </button>
      ) : (
        <>
        <p className="m-sec" role="status">Les étudiants n'entrent qu'après votre clic sur « Démarrer la séance ».</p>
        <button
          className="m-btn m-btn--cyan"
          disabled={(!salle.salle && salle.seance.mode !== "salle") || envoi}
          onClick={() => void agir("demarrer")}
        >
          <Broadcast weight="bold" aria-hidden="true" /> {envoi ? "Démarrage…" : "Démarrer la séance"}
        </button>
        </>
      )}
      <dialog ref={confirmation} className="e-dialogue" aria-labelledby="fin-titre">
        <h2 id="fin-titre">Terminer la séance ?</h2>
        <p className="m-sec">
          L'heure de fin est enregistrée et la présence de chaque étudiant est calculée maintenant. Une séance terminée ne se rouvre pas.
        </p>
        <div className="e-dialogue__actions">
          <button className="m-btn m-btn--trait" onClick={() => confirmation.current?.close()}>Continuer le cours</button>
          <button className="m-btn m-btn--encre" disabled={envoi} onClick={() => void agir("terminer")}>
            {envoi ? "Envoi…" : "Terminer"}
          </button>
        </div>
      </dialog>
    </div>
  );
}

const NIVEAUX: [Niveau, string][] = [["clair", "Clair"], ["moitie", "À moitié"], ["perdu", "Pas du tout"]];

/** « Vous suivez ? » : l'étudiant donne son avis quand il veut ; l'enseignant ne voit que le total. */
function Humeur({ onChoix }: { onChoix: (n: Niveau) => void }) {
  const [choix, setChoix] = useState<Niveau | null>(null);
  return (
    <div className="s-humeur" role="group" aria-labelledby="humeur-titre">
      <span id="humeur-titre">Vous suivez ?</span>
      <div className="s-humeur__choix">
        {NIVEAUX.map(([n, texte]) => (
          <button
            key={n}
            type="button"
            aria-pressed={choix === n}
            onClick={() => {
              setChoix(n);
              onChoix(n);
            }}
          >
            {texte}
          </button>
        ))}
      </div>
    </div>
  );
}

const RELEVE = 15_000;

/** Thermomètre de l'enseignant : avis des 10 dernières minutes, relevés toutes les 15 s. */
function Thermometre({ seanceId }: { seanceId: number }) {
  const [avis, setAvis] = useState<components["schemas"]["Comprehension"] | null>(null);
  useEffect(() => {
    const relever = () =>
      api
        .GET("/seances/{seance_id}/comprehension", { params: { path: { seance_id: seanceId } } })
        .then(({ data }) => data && setAvis(data))
        .catch(() => undefined); // hors connexion : on garde le dernier relevé
    void relever();
    const minuterie = setInterval(relever, RELEVE);
    return () => clearInterval(minuterie);
  }, [seanceId]);
  if (!avis) return null;
  const total = avis.clair + avis.moitie + avis.perdu;
  return (
    <section className="cv-thermo" aria-labelledby="thermo-titre">
      <h2 id="thermo-titre">Les étudiants suivent-ils ?</h2>
      {total === 0 ? (
        <p className="m-sec">Pas encore d'avis des étudiants.</p>
      ) : (
        <>
          <div className="cv-thermo__barre" aria-hidden="true">
            {NIVEAUX.map(([n]) => avis[n] > 0 && <span key={n} className={`cv-thermo--${n}`} style={{ flexGrow: avis[n] }} />)}
          </div>
          <ul>
            {NIVEAUX.map(([n, texte]) => (
              <li key={n}>
                <span className={`cv-thermo__pastille cv-thermo--${n}`} aria-hidden="true" />
                {texte} <strong>{avis[n]}</strong>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

/** « Je suis là » : 60 secondes pour confirmer, sinon ce temps n'est pas compté. */
function JeSuisLa({ expire, onConfirmer }: { expire: number; onConfirmer: () => void }) {
  const bouton = useRef<HTMLButtonElement>(null);
  const [reste, setReste] = useState(() => Math.max(0, Math.ceil((expire - Date.now()) / 1000)));
  useEffect(() => {
    bouton.current?.focus();
    const t = setInterval(() => setReste(Math.max(0, Math.ceil((expire - Date.now()) / 1000))), 1000);
    return () => clearInterval(t);
  }, [expire]);
  return (
    <div className="s-verif" role="alertdialog" aria-labelledby="verif-titre" aria-describedby="verif-texte">
      <div>
        <p id="verif-titre" className="s-verif__titre">{reste > 0 ? "Toujours là ?" : "Délai dépassé"}</p>
        <p id="verif-texte">
          {reste > 0
            ? "Confirmez dans les 60 secondes pour que ce temps compte dans votre présence."
            : "Le temps depuis la vérification précédente ne sera pas compté."}
        </p>
      </div>
      <p className="s-verif__temps">
        {reste} s<span className="sr-only"> restantes</span>
      </p>
      <button ref={bouton} className="m-btn m-btn--cyan" onClick={onConfirmer}>
        {reste > 0 ? "Je suis là" : "Fermer"}
      </button>
    </div>
  );
}

/** Transcription de la voix de l'enseignant, base du résumé de fin de cours (SPEC F6). */
function Transcription({ seanceId }: { seanceId: number }) {
  const [actif, setActif] = useState(false);
  const { etat, envoyes } = useTranscription(seanceId, actif);
  if (!transcriptionPossible)
    return <p className="m-sec cv-transcription">Transcription indisponible dans ce navigateur : utilisez Chrome ou Edge.</p>;
  const texte =
    etat === "refusee" ? "Micro refusé : autorisez-le dans le navigateur, puis réessayez."
    : etat === "erreur" ? "La transcription s'est interrompue. Réessayez."
    : actif ? `Transcription en cours : ${envoyes} phrase${envoyes > 1 ? "s" : ""} enregistrée${envoyes > 1 ? "s" : ""}.`
    : "Votre voix sert au résumé de fin de cours. Rien n'est enregistré tant que la transcription est arrêtée.";
  return (
    <div className="cv-transcription">
      <button type="button" className="m-btn m-btn--trait" aria-pressed={actif} onClick={() => setActif((a) => !a)}>
        {actif ? <MicrophoneSlash aria-hidden="true" /> : <Microphone aria-hidden="true" />}
        {actif ? "Arrêter la transcription" : "Activer la transcription"}
      </button>
      <p className="m-sec" role="status">{texte}</p>
    </div>
  );
}
