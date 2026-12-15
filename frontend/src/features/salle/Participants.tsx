import { useEffect, useState } from "react";
import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type Reponse = components["schemas"]["Participants"];
const RELEVE = 15_000;
const initiales = (nom: string) => nom.split(" ").map((x) => x[0]).slice(0, 2).join("").toUpperCase();

/** Étudiants dont la page du cours est ouverte. L'enseignant voit aussi ceux qui ne sont pas là. */
export function Participants({ seanceId, active, enseignant }: { seanceId: number; active: boolean; enseignant: boolean }) {
  const [r, setR] = useState<Reponse | null>(null);
  useEffect(() => {
    const relever = () =>
      api
        .GET("/seances/{seance_id}/participants", { params: { path: { seance_id: seanceId } } })
        .then(({ data }) => data && setR(data))
        .catch(() => undefined);
    void relever();
    if (!active) return;
    const minuterie = setInterval(() => document.visibilityState === "visible" && relever(), RELEVE);
    return () => clearInterval(minuterie);
  }, [seanceId, active]);

  if (!r) return <div className="s-contenu" />;
  const connectes = r.participants.filter((p) => p.en_ligne).length;
  return (
    <div className="s-contenu s-participants">
      <p className="m-sec">
        {connectes} étudiant{connectes > 1 ? "s" : ""} sur {r.inscrits} {connectes > 1 ? "suivent" : "suit"} le cours sur cette page
      </p>
      <ul>
        {r.participants.map((p, i) => (
          <li key={i} data-absent={!p.en_ligne || undefined}>
            <span className="m-avatar" aria-hidden="true">{initiales(p.nom)}</span>
            {p.nom}
            <span className="m-sec">{p.moi ? "Vous" : enseignant ? (p.en_ligne ? "Connecté(e)" : "Pas sur la page") : ""}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
