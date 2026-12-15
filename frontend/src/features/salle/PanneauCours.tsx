import { useState } from "react";
import { ChatCircleText, FilePdf, Question as IconeQuestion, Users } from "@phosphor-icons/react";
import { Discussion } from "./Discussion";
import { Participants } from "./Participants";
import { Questions } from "./Questions";
import { Supports } from "./Supports";

const SECTIONS = [
  { id: "questions", label: "Questions", icone: IconeQuestion },
  { id: "discussion", label: "Discussion", icone: ChatCircleText },
  { id: "supports", label: "Supports", icone: FilePdf },
  { id: "participants", label: "Participants", icone: Users },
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
      {section === "questions" && <Questions seanceId={seanceId} ouverte={ouverte} active={active} enseignant={enseignant} />}
      {section === "discussion" && <Discussion seanceId={seanceId} ouverte={ouverte} active={active} />}
      {section === "supports" && <Supports seanceId={seanceId} enseignant={enseignant} />}
      {section === "participants" && <Participants seanceId={seanceId} active={active} enseignant={enseignant} />}
    </aside>
  );
}
