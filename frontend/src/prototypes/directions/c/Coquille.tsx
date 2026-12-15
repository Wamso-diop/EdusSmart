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
import { LogoEduSmart } from "@/components/LogoEduSmart";
import { etudiant, profil } from "../../data";
import "./c.css";

const nav: { label: string; court: string; icone: Icon }[] = [
  { label: "Accueil", court: "Accueil", icone: House },
  { label: "Mes cours", court: "Cours", icone: BookOpenText },
  { label: "Emploi du temps", court: "Planning", icone: CalendarDots },
  { label: "Contrôles continus", court: "CC", icone: Exam },
  { label: "Résultats", court: "Notes", icone: ChartBar },
  { label: "Présences", court: "Présences", icone: UserCheck },
];

/** Coquille de la direction C : menu latéral (ordinateur), barre et cinq onglets (téléphone). */
export function Coquille({
  actif,
  children,
}: {
  actif: string;
  children: ReactNode;
}) {
  const cloche = (
    <button className="dc-icone" aria-label="Notifications, 2 non lues">
      <Bell aria-hidden="true" />
    </button>
  );
  return (
    <div className="dc">
      <div className="dc-cadre">
        <aside className="dc-menu" aria-label="Menu principal">
          <div className="dc-menu__dedans">
            <LogoEduSmart />
            <p className="dc-ecole">
              École nationale supérieure polytechnique de Douala
            </p>
            <nav className="dc-nav">
              {nav.map(({ label, icone: Icone }) => (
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
            <a className="dc-profil" href="#">
              <span className="dc-avatar" aria-hidden="true">
                {etudiant.initiales}
              </span>
              <span>
                {profil.nom}
                <small>{profil.parcours}</small>
              </span>
            </a>
          </div>
        </aside>

        <header className="dc-barre">
          <LogoEduSmart />
          <div>
            <button className="dc-icone" aria-label="Rechercher">
              <MagnifyingGlass aria-hidden="true" />
            </button>
            {cloche}
          </div>
        </header>

        <div className="dc-outils">
          <button className="dc-recherche">
            <MagnifyingGlass aria-hidden="true" />
            Rechercher un cours, un CC, un enseignant
            <kbd>Ctrl K</kbd>
          </button>
          {cloche}
        </div>

        <main className="dc-contenu">{children}</main>

        <nav className="dc-onglets" aria-label="Navigation">
          {nav.slice(0, 5).map(({ label, court, icone: Icone }) => (
            <a
              key={label}
              href="#"
              className="dc-onglet"
              aria-current={label === actif ? "page" : undefined}
            >
              <span>
                <Icone
                  weight={label === actif ? "fill" : "regular"}
                  aria-hidden="true"
                />
              </span>
              {court}
            </a>
          ))}
        </nav>
      </div>
    </div>
  );
}

/** Cachet de l'école : double anneau, nom de l'école en cercle, marque EduSmart au centre. Décoratif. */
export function Cachet() {
  return (
    <span className="dc-cachet" aria-hidden="true">
      <svg viewBox="0 0 120 120">
        <defs>
          <path
            id="dc-cercle"
            d="M60 60 m-47 0 a47 47 0 1 1 94 0 a47 47 0 1 1 -94 0"
          />
        </defs>
        <circle
          cx="60"
          cy="60"
          r="58"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
        />
        <circle
          cx="60"
          cy="60"
          r="38"
          fill="var(--logo-fond)"
          stroke="currentColor"
          strokeWidth="0.8"
        />
        <text className="dc-cachet__texte">
          <textPath href="#dc-cercle" textLength="290" lengthAdjust="spacing">
            École nationale supérieure polytechnique, Douala
          </textPath>
        </text>
      </svg>
      <LogoEduSmart withName={false} />
    </span>
  );
}
