import { useEffect, useState, type ComponentProps, type ReactNode } from "react";
import { Link, useInRouterContext } from "react-router";
import {
  Bell,
  BookOpenText,
  CalendarDots,
  ChartBar,
  Exam,
  FileText,
  House,
  MagnifyingGlass,
  SignOut,
  Table,
  UserCheck,
  type Icon,
} from "@phosphor-icons/react";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import { Notifications } from "@/components/Notifications";
import { useNotifications } from "@/lib/notifications";
import { Recherche } from "@/components/Recherche";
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

type Entree = { label: string; court: string; icone: Icon; vers?: string };
const navEtudiant: Entree[] = [
  { label: "Accueil", court: "Accueil", icone: House, vers: "/" },
  { label: "Mes cours", court: "Cours", icone: BookOpenText, vers: "/programme" },
  { label: "Emploi du temps", court: "Planning", icone: CalendarDots, vers: "/emploi-du-temps" },
  { label: "Contrôles continus", court: "CC", icone: Exam, vers: "/cc" },
  { label: "Résultats", court: "Notes", icone: ChartBar, vers: "/resultats" },
  { label: "Présences", court: "Présences", icone: UserCheck, vers: "/presences" },
];
const navGestion: Entree[] = [
  { label: "Accueil", court: "Accueil", icone: House, vers: "/" },
  { label: "Programme", court: "Programme", icone: BookOpenText, vers: "/programme" },
  { label: "Emploi du temps", court: "Planning", icone: CalendarDots, vers: "/emploi-du-temps" },
];
// Scolarité et administrateur : la grille des enseignements (SPEC F2).
const navReferentiel: Entree[] = [
  ...navGestion,
  { label: "Grille", court: "Grille", icone: Table, vers: "/grille" },
  { label: "Justificatifs", court: "Justificatifs", icone: FileText, vers: "/justificatifs" },
];
const navEnseignant: Entree[] = [
  { label: "Accueil", court: "Accueil", icone: House, vers: "/" },
  { label: "Mes EC", court: "EC", icone: BookOpenText },
  { label: "Emploi du temps", court: "Planning", icone: CalendarDots, vers: "/emploi-du-temps" },
  { label: "Évaluations", court: "Évals", icone: Exam, vers: "/evaluations" },
  { label: "Présences", court: "Présences", icone: UserCheck },
  { label: "Résultats", court: "Notes", icone: ChartBar },
];

/** Lien du routeur quand l'écran existe ; sinon ancre inerte des maquettes (hors routeur). */
function Lien({ vers, ...props }: ComponentProps<"a"> & { vers?: string }) {
  // Les maquettes (?maquette=) tournent hors du routeur : leurs liens restent inertes.
  const routeur = useInRouterContext();
  return vers && routeur ? <Link to={vers} {...props} /> : <a href="#" {...props} />;
}

/** Coquille de l'espace étudiant : menu latéral (ordinateur), barre et onglets (téléphone). */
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
  const complete = {
    etudiant: navEtudiant,
    enseignant: navEnseignant,
    gestion: utilisateur?.roles.some((r) => r === "admin" || r === "scolarite") ? navReferentiel : navGestion,
  }[role];
  // Dans l'application, on n'affiche pas d'entrée ni de bouton qui ne mène nulle part ;
  // les maquettes (sans session) gardent tout.
  const navigation = utilisateur ? complete.filter((e) => e.vers) : complete;
  // Sans session (maquettes ?maquette=), les données de démonstration de l'étape 1.
  const moi = utilisateur
    ? identite(utilisateur)
    : role === "enseignant"
      ? enseignant
      : { ...profil, initiales: etudiant.initiales };
  const gestion = role === "gestion" && !utilisateur; // maquette de gestion : ni recherche ni cloche
  const notifs = useNotifications(utilisateur?.id ?? 0, Boolean(utilisateur));
  const [cherche, setCherche] = useState(false);
  useEffect(() => {
    if (!utilisateur) return;
    const raccourci = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCherche((o) => !o);
      }
    };
    window.addEventListener("keydown", raccourci);
    return () => window.removeEventListener("keydown", raccourci);
  }, [utilisateur]);
  const ouvrir = () => setCherche(true);
  const cloche = utilisateur ? (
    <Notifications {...notifs} />
  ) : (
    <button className="m-icone-btn m-cloche" aria-label="Notifications, 2 non lues">
      <Bell aria-hidden="true" />
    </button>
  );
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
      <div className="m-cadre">
        <aside className="m-menu" aria-label="Menu principal">
          <LogoEduSmart />
          <p className="m-ecole">École nationale supérieure polytechnique de Douala</p>
          <nav className="m-nav">
            {navigation.map(({ label, icone: Icone, vers }) => (
              <Lien
                key={label}
                vers={vers}
                aria-current={label === actif ? "page" : undefined}
              >
                <Icone
                  weight={label === actif ? "fill" : "regular"}
                  aria-hidden="true"
                />
                {label}
              </Lien>
            ))}
          </nav>
          <div className="m-profil">
            <span className="m-avatar" aria-hidden="true">
              {moi.initiales}
            </span>
            <span>
              <span className="m-profil__nom">{moi.nom}</span>
              <span className="m-sec">{moi.parcours}</span>
            </span>
          </div>
        </aside>

        <header className="m-barre">
          <LogoEduSmart />
          <div className="m-barre__droite">
            {!gestion && (
              <>
                <button className="m-icone-btn" aria-label="Rechercher" onClick={ouvrir}>
                  <MagnifyingGlass aria-hidden="true" />
                </button>
                {cloche}
              </>
            )}
            {deconnexion}
          </div>
        </header>

        <main className="m-contenu">
          <div className="m-outils">
            {!gestion && (
              <>
                <button className="m-recherche" onClick={ouvrir}>
                  <MagnifyingGlass aria-hidden="true" />
                  {role === "enseignant"
                    ? "Rechercher une séance, un EC, une page"
                    : role === "gestion"
                      ? "Rechercher une séance, une page"
                      : "Rechercher un cours, un CC, une page"}
                  <kbd>Ctrl K</kbd>
                </button>
                {cloche}
              </>
            )}
            {deconnexion}
          </div>
          {children}
        </main>
        {utilisateur && (
          <Recherche
            ouvert={cherche}
            changer={setCherche}
            roles={utilisateur.roles}
            pages={navigation.flatMap((e) => (e.vers ? [{ label: e.label, vers: e.vers }] : []))}
          />
        )}

        {navigation.length > 1 && (
          <nav className="m-onglets" aria-label="Navigation">
            {/* Téléphone : 5 onglets au plus, les écrans qui existent d'abord. */}
            {navigation.slice(0, 5).map(({ court, label, icone: Icone, vers }) => (
              <Lien
                key={label}
                vers={vers}
                className="m-onglet"
                aria-current={label === actif ? "page" : undefined}
              >
                <Icone
                  weight={label === actif ? "fill" : "regular"}
                  aria-hidden="true"
                />
                {court}
              </Lien>
            ))}
          </nav>
        )}
      </div>
    </div>
  );
}
