import type { ReactNode } from "react";
import {
  Bell,
  BookOpenText,
  CalendarDots,
  ChartBar,
  Exam,
  House,
  MagnifyingGlass,
  UserCheck,
  type Icon,
} from "@phosphor-icons/react";
import { CameroonFlag } from "@/components/CameroonFlag";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import "./base.css";
import "./maquette.css";
import { enseignant, etudiant, profil } from "./data";

type Entree = { label: string; court: string; icone: Icon };
const navEtudiant: Entree[] = [
  { label: "Accueil", court: "Accueil", icone: House },
  { label: "Mes cours", court: "Cours", icone: BookOpenText },
  { label: "Emploi du temps", court: "Planning", icone: CalendarDots },
  { label: "Contrôles continus", court: "CC", icone: Exam },
  { label: "Résultats", court: "Notes", icone: ChartBar },
  { label: "Présences", court: "Présences", icone: UserCheck },
];
const navEnseignant: Entree[] = [
  { label: "Accueil", court: "Accueil", icone: House },
  { label: "Mes EC", court: "EC", icone: BookOpenText },
  { label: "Emploi du temps", court: "Planning", icone: CalendarDots },
  { label: "Évaluations", court: "Évals", icone: Exam },
  { label: "Présences", court: "Présences", icone: UserCheck },
  { label: "Résultats", court: "Notes", icone: ChartBar },
];

/** Coquille de l'espace étudiant : drapeau, menu latéral (ordinateur), barre et onglets (téléphone). */
export function Coquille({
  actif,
  role = "etudiant",
  children,
}: {
  actif: string;
  role?: "etudiant" | "enseignant";
  children: ReactNode;
}) {
  const navigation = role === "enseignant" ? navEnseignant : navEtudiant;
  const moi =
    role === "enseignant"
      ? enseignant
      : { ...profil, initiales: etudiant.initiales };
  return (
    <div className="proto" data-maquette>
      <CameroonFlag />
      <div className="m-cadre">
        <aside className="m-menu" aria-label="Menu principal">
          <LogoEduSmart />
          <nav className="m-nav">
            {navigation.map(({ label, icone: Icone }) => (
              <a
                key={label}
                href="#"
                aria-current={label === actif ? "page" : undefined}
              >
                <Icone
                  weight={label === actif ? "fill" : "regular"}
                  aria-hidden="true"
                />
                {label}
              </a>
            ))}
          </nav>
          <a className="m-profil" href="#">
            <span className="m-avatar" aria-hidden="true">
              {moi.initiales}
            </span>
            <span>
              <span className="m-profil__nom">{moi.nom}</span>
              <span className="m-sec">{moi.parcours}</span>
            </span>
          </a>
        </aside>

        <header className="m-barre">
          <LogoEduSmart />
          <div className="m-barre__droite">
            <button className="m-icone-btn" aria-label="Rechercher">
              <MagnifyingGlass aria-hidden="true" />
            </button>
            <button
              className="m-icone-btn m-cloche"
              aria-label="Notifications, 2 non lues"
            >
              <Bell aria-hidden="true" />
            </button>
          </div>
        </header>

        <main className="m-contenu">
          <div className="m-outils">
            <button className="m-recherche">
              <MagnifyingGlass aria-hidden="true" />
              {role === "enseignant"
                ? "Rechercher un étudiant, un EC, une évaluation"
                : "Rechercher un cours, un CC, un enseignant"}
              <kbd>Ctrl K</kbd>
            </button>
            <button
              className="m-icone-btn m-cloche"
              aria-label="Notifications, 2 non lues"
            >
              <Bell aria-hidden="true" />
            </button>
          </div>
          {children}
        </main>

        <nav className="m-onglets" aria-label="Navigation">
          {navigation.slice(0, 5).map(({ court, label, icone: Icone }) => (
            <a
              key={label}
              href="#"
              className="m-onglet"
              aria-current={label === actif ? "page" : undefined}
            >
              <Icone
                weight={label === actif ? "fill" : "regular"}
                aria-hidden="true"
              />
              {court}
            </a>
          ))}
        </nav>
      </div>
    </div>
  );
}
