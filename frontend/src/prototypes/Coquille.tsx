import type { ReactNode } from "react";
import {
  Bell,
  BookOpenText,
  CalendarDots,
  ChartBar,
  Exam,
  House,
  MagnifyingGlass,
  SignOut,
  UserCheck,
  type Icon,
} from "@phosphor-icons/react";
import { CameroonFlag } from "@/components/CameroonFlag";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import {
  deconnecter,
  useSession,
  type Utilisateur,
} from "@/features/auth/session";
import "@/styles/composants.css";
import { enseignant, etudiant, profil } from "./data";

const LIBELLES: Record<string, string> = {
  etudiant: "Étudiant",
  delegue: "Délégué",
  enseignant: "Enseignant",
  resp_filiere: "Responsable de filière",
  chef_departement: "Chef de département",
  scolarite: "Scolarité",
  admin: "Administration",
};

function identite(u: Utilisateur) {
  const nom = [u.prenom, u.nom].filter(Boolean).join(" ");
  const initiales = [u.prenom, u.nom]
    .map((x) => x.trim()[0] ?? "")
    .join("")
    .toUpperCase();
  return {
    nom,
    initiales,
    parcours: u.roles.map((r) => LIBELLES[r] ?? r).join(", "),
  };
}

async function sortir() {
  await deconnecter();
  window.location.assign("/connexion");
}

type Entree = { label: string; court: string; icone: Icon };
const navEtudiant: Entree[] = [
  { label: "Accueil", court: "Accueil", icone: House },
  { label: "Mes cours", court: "Cours", icone: BookOpenText },
  { label: "Emploi du temps", court: "Planning", icone: CalendarDots },
  { label: "Contrôles continus", court: "CC", icone: Exam },
  { label: "Résultats", court: "Notes", icone: ChartBar },
  { label: "Présences", court: "Présences", icone: UserCheck },
];
const navGestion: Entree[] = [
  { label: "Accueil", court: "Accueil", icone: House },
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
  role?: "etudiant" | "enseignant" | "gestion";
  children: ReactNode;
}) {
  const utilisateur = useSession((s) => s.utilisateur);
  const navigation = {
    etudiant: navEtudiant,
    enseignant: navEnseignant,
    gestion: navGestion,
  }[role];
  // Sans session (maquettes ?maquette=), les données de démonstration de l'étape 1.
  const moi = utilisateur
    ? identite(utilisateur)
    : role === "enseignant"
      ? enseignant
      : { ...profil, initiales: etudiant.initiales };
  // Gestion (scolarité, admin, responsables) : recherche et notifications arrivent plus tard ;
  // on n'affiche pas de bouton qui ne fait rien.
  const gestion = role === "gestion";
  const deconnexion = utilisateur && (
    <button
      className="m-icone-btn"
      aria-label="Se déconnecter"
      onClick={sortir}
    >
      <SignOut aria-hidden="true" />
    </button>
  );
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
            {!gestion && (
              <>
                <button className="m-icone-btn" aria-label="Rechercher">
                  <MagnifyingGlass aria-hidden="true" />
                </button>
                <button
                  className="m-icone-btn m-cloche"
                  aria-label="Notifications, 2 non lues"
                >
                  <Bell aria-hidden="true" />
                </button>
              </>
            )}
            {deconnexion}
          </div>
        </header>

        <main className="m-contenu">
          <div className="m-outils">
            {!gestion && (
              <>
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
              </>
            )}
            {deconnexion}
          </div>
          {children}
        </main>

        {navigation.length > 1 && (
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
        )}
      </div>
    </div>
  );
}
