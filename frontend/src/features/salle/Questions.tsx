import { useCallback, useEffect, useState } from "react";
import { CaretUp, CheckCircle, Question as IconeQuestion } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Saisie } from "./Saisie";

type Question = components["schemas"]["Question"];
const RELEVE = 5_000;

/** Questions votées (SPEC F4) : l'étudiant pose et soutient, l'enseignant marque « répondue ».
 * Le serveur renvoie l'ordre : sans réponse d'abord, les plus soutenues en tête. */
export function Questions({ seanceId, ouverte, active, enseignant }: { seanceId: number; ouverte: boolean; active: boolean; enseignant: boolean }) {
  const [questions, setQuestions] = useState<Question[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const chemin = { path: { seance_id: seanceId } };

  const relever = useCallback(
    () =>
      api
        .GET("/seances/{seance_id}/questions", { params: { path: { seance_id: seanceId } } })
        .then(({ data }) => data && setQuestions(data))
        .catch(() => undefined),
    [seanceId],
  );
  useEffect(() => {
    void relever();
    if (!active) return;
    const minuterie = setInterval(() => document.visibilityState === "visible" && relever(), RELEVE);
    return () => clearInterval(minuterie);
  }, [relever, active]);

  const agir = async (appel: Promise<{ error?: unknown; response: Response }>) => {
    setErreur(null);
    try {
      const { error, response } = await appel;
      if (!response.ok) setErreur(messageErreur(error));
      await relever();
    } catch {
      setErreur("Pas de connexion internet. Réessayez.");
    }
  };
  const voter = (q: Question) => {
    const params = { path: { seance_id: seanceId, question_id: q.id } };
    void agir(
      q.mon_vote
        ? api.DELETE("/seances/{seance_id}/questions/{question_id}/vote", { params })
        : api.PUT("/seances/{seance_id}/questions/{question_id}/vote", { params }),
    );
  };
  const repondue = (q: Question) =>
    void agir(api.POST("/seances/{seance_id}/questions/{question_id}/repondue", { params: { path: { seance_id: seanceId, question_id: q.id } } }));
  const poser = async (texte: string) => {
    const { error, response } = await api.POST("/seances/{seance_id}/questions", { params: chemin, body: { texte } });
    if (!response.ok) return messageErreur(error);
    await relever();
    return null;
  };

  return (
    <>
      <div className="s-contenu">
        {erreur && <p className="c-erreur-champ" role="alert">{erreur}</p>}
        {questions?.length === 0 && (
          <div className="cv-vide">
            <IconeQuestion aria-hidden="true" />
            <p className="cv-vide__titre">Aucune question pour l'instant.</p>
            <p className="m-sec">
              {enseignant
                ? "Les questions des étudiants s'affichent ici, les plus soutenues en tête. Marquez-les « répondue » après y avoir répondu à l'oral."
                : "Posez la vôtre : la classe pourra la soutenir."}
            </p>
          </div>
        )}
        <ul className="s-questions">
          {questions?.map((q) => {
            const peutVoter = !enseignant && !q.moi && ouverte && !q.repondue;
            const soutiens = `${q.votes} soutien${q.votes > 1 ? "s" : ""}`;
            return (
              <li key={q.id} data-repondue={q.repondue || undefined}>
                {peutVoter ? (
                  <button className="s-vote" aria-pressed={q.mon_vote} aria-label={`Soutenir cette question, ${soutiens}`} onClick={() => voter(q)}>
                    <CaretUp weight="bold" aria-hidden="true" />
                    {q.votes}
                  </button>
                ) : (
                  <span className="s-vote cv-vote--fixe" aria-label={soutiens}>
                    <CaretUp weight="bold" aria-hidden="true" />
                    {q.votes}
                  </span>
                )}
                <div>
                  <p className="cv-message">{q.texte}</p>
                  <p className="m-sec">
                    {q.moi ? "Votre question" : q.auteur}
                    {q.repondue && (
                      <span className="s-repondue">
                        <CheckCircle weight="fill" aria-hidden="true" />
                        Répondue
                      </span>
                    )}
                  </p>
                  {enseignant && ouverte && !q.repondue && (
                    <button className="m-btn m-btn--trait cv-repondue" onClick={() => repondue(q)}>
                      Marquer répondue
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      </div>
      {ouverte && !enseignant && <Saisie label="Poser la question" placeholder="Poser une question à l'enseignant" max={300} envoyer={poser} />}
      {!ouverte && <p className="m-sec cv-panneau__ferme">Les questions sont ouvertes pendant le cours.</p>}
    </>
  );
}
