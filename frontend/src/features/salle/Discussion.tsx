import { useEffect, useRef, useState } from "react";
import { ChatCircleText } from "@phosphor-icons/react";
import { heure } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Saisie } from "./Saisie";

type Message = components["schemas"]["Message"];
const RELEVE = 4_000;

/** Discussion de la séance (SPEC F4) : relevée toutes les 4 s, écriture pendant le cours.
 * Le relevé ne demande que les messages nouveaux : quelques octets sur un réseau lent. */
export function Discussion({ seanceId, ouverte, active }: { seanceId: number; ouverte: boolean; active: boolean }) {
  const [messages, setMessages] = useState<Message[]>([]);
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

  const envoyer = async (texte: string) => {
    const { data, error } = await api.POST("/seances/{seance_id}/messages", { params: { path: { seance_id: seanceId } }, body: { texte } });
    if (!data) return messageErreur(error);
    ajouter([data]);
    return null;
  };

  return (
    <>
      <div className="s-contenu">
        {messages.length === 0 && (
          <div className="cv-vide">
            <ChatCircleText aria-hidden="true" />
            <p className="cv-vide__titre">Aucun message pour l'instant.</p>
            <p className="m-sec">Les messages de la classe s'affichent ici pendant le cours.</p>
          </div>
        )}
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
      {ouverte ? (
        <Saisie label="Envoyer le message" placeholder="Écrire à la classe" max={500} envoyer={envoyer} />
      ) : (
        <p className="m-sec cv-panneau__ferme">La discussion est ouverte pendant le cours.</p>
      )}
    </>
  );
}
