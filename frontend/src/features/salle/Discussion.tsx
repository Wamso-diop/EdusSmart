import { useEffect, useRef, useState, type FormEvent } from "react";
import { PaperPlaneRight, WarningCircle } from "@phosphor-icons/react";
import { heure } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type Message = components["schemas"]["Message"];
const RELEVE = 4_000;

/** Discussion de la séance (SPEC F4) : relevée toutes les 4 s, écriture pendant le cours.
 * Le relevé ne demande que les messages nouveaux : quelques octets sur un réseau lent. */
export function Discussion({ seanceId, ouverte, active }: { seanceId: number; ouverte: boolean; active: boolean }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [texte, setTexte] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);
  const dernier = useRef(0);
  const fil = useRef<HTMLOListElement>(null);

  const ajouter = (nouveaux: Message[]) => {
    const neufs = nouveaux.filter((m) => m.id > dernier.current);
    if (!neufs.length) return;
    dernier.current = neufs[neufs.length - 1].id;
    setMessages((l) => [...l, ...neufs]);
  };

  useEffect(() => {
    const relever = () =>
      api
        .GET("/seances/{seance_id}/messages", { params: { path: { seance_id: seanceId }, query: { apres: dernier.current } } })
        .then(({ data }) => data && ajouter(data))
        .catch(() => undefined); // hors connexion : le relevé suivant rattrape
    void relever();
    if (!active) return;
    const minuterie = setInterval(() => document.visibilityState === "visible" && relever(), RELEVE);
    return () => clearInterval(minuterie);
  }, [seanceId, active]);

  useEffect(() => {
    fil.current?.lastElementChild?.scrollIntoView({ block: "nearest" });
  }, [messages.length]);

  const envoyer = async (e: FormEvent) => {
    e.preventDefault();
    if (!texte.trim() || envoi) return;
    setEnvoi(true);
    setErreur(null);
    try {
      const { data, error } = await api.POST("/seances/{seance_id}/messages", {
        params: { path: { seance_id: seanceId } },
        body: { texte: texte.trim() },
      });
      if (!data) return setErreur(messageErreur(error));
      setTexte("");
      ajouter([data]);
    } catch {
      setErreur("Message non envoyé : pas de connexion internet. Réessayez.");
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <aside className="s-panneau cv-panneau" aria-labelledby="discussion-titre">
      <h2 id="discussion-titre" className="cv-panneau__titre">Discussion</h2>
      <div className="s-contenu">
        {messages.length === 0 && <p className="m-sec">Aucun message pour l'instant.</p>}
        <ol className="s-messages" ref={fil} role="log" aria-label="Messages de la séance">
          {messages.map((m) => (
            <li key={m.id} data-enseignant={m.enseignant || undefined}>
              <p className="s-messages__tete">
                <span>{m.moi ? "Vous" : m.auteur}{m.enseignant && !m.moi ? ", enseignant(e)" : ""}</span>
                <time dateTime={m.cree_le}>{heure(m.cree_le)}</time>
              </p>
              <p className="cv-message">{m.texte}</p>
            </li>
          ))}
        </ol>
      </div>
      {erreur && (
        <p className="k-message k-message--erreur cv-panneau__erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {ouverte ? (
        <form className="s-saisie" onSubmit={envoyer}>
          <label htmlFor="saisie-message" className="sr-only">Écrire un message</label>
          <input id="saisie-message" value={texte} maxLength={500} onChange={(e) => setTexte(e.target.value)}
            placeholder="Écrire à la classe" autoComplete="off" />
          <button className="s-envoyer" aria-label="Envoyer le message" disabled={envoi}>
            <PaperPlaneRight weight="fill" aria-hidden="true" />
          </button>
        </form>
      ) : (
        <p className="m-sec cv-panneau__ferme">La discussion est ouverte pendant le cours.</p>
      )}
    </aside>
  );
}
