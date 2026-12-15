import { useState } from "react";
import { ChatCircleText, Question as IconeQuestion } from "@phosphor-icons/react";
import { Discussion } from "./Discussion";
import { Questions } from "./Questions";

const SECTIONS = [
  { id: "questions", label: "Questions", icone: IconeQuestion },
  { id: "discussion", label: "Discussion", icone: ChatCircleText },
] as const;

/** Panneau du cours (DESIGN : 380 px à droite, sous les commandes au téléphone). */
export function PanneauCours({ seanceId, ouverte, active, enseignant }: { seanceId: number; ouverte: boolean; active: boolean; enseignant: boolean }) {
  const [section, setSection] = useState<(typeof SECTIONS)[number]["id"]>("questions");
  return (
    <aside className="s-panneau cv-panneau" aria-label="Panneau du cours">
      <nav className="s-sections cv-sections" aria-label="Sections du panneau">
        {SECTIONS.map(({ id, label, icone: Icone }) => (
          <button key={id} type="button" aria-pressed={section === id} onClick={() => setSection(id)}>
            <Icone weight={section === id ? "fill" : "regular"} aria-hidden="true" />
            {label}
          </button>
        ))}
      </nav>
      {section === "questions" ? (
        <Questions seanceId={seanceId} ouverte={ouverte} active={active} enseignant={enseignant} />
      ) : (
        <Discussion seanceId={seanceId} ouverte={ouverte} active={active} />
      )}
    </aside>
  );
}
