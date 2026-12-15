import { lazy, Suspense, useEffect, useState, type ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router";
import { rafraichir, rolePrincipal, useSession } from "@/features/auth/session";
import { api } from "@/lib/api/client";
import { type ApiStatus, statusLabel } from "@/lib/api/status";

// Chaque écran est chargé à la demande (bundle initial < 250 Ko, CLAUDE.md règle 3).
const Connexion = lazy(() => import("@/features/auth/Connexion"));
const PremierMotDePasse = lazy(() => import("@/features/auth/PremierMotDePasse"));
const Inscription = lazy(() => import("@/features/auth/Inscription"));
const EnAttente = lazy(() => import("@/features/auth/EnAttente"));
const Comptes = lazy(() => import("@/features/comptes/Comptes"));
const Programme = lazy(() => import("@/features/grille/Programme"));
const Grille = lazy(() => import("@/features/grille/Grille"));
const EmploiDuTemps = lazy(() => import("@/features/seances/EmploiDuTemps"));
const Planifier = lazy(() => import("@/features/seances/Planifier"));
const MesPresences = lazy(() => import("@/features/presences/MesPresences"));
const Justificatifs = lazy(() => import("@/features/justificatifs/Justificatifs"));
const Scan = lazy(() => import("@/features/salle/Scan"));
const ClasseVirtuelle = lazy(() => import("@/features/salle/ClasseVirtuelle"));
const AccueilResponsable = lazy(() => import("@/features/accueil/AccueilResponsable"));
const Evaluations = lazy(() => import("@/features/cc/Evaluations"));
const MesCC = lazy(() => import("@/features/cc/MesCC"));
const MesResultats = lazy(() => import("@/features/cc/Resultats").then((m) => ({ default: m.MesResultats })));
const ResultatCC = lazy(() => import("@/features/cc/Resultats").then((m) => ({ default: m.ResultatCC })));
const Correction = lazy(() => import("@/features/cc/Correction"));
const Passage = lazy(() => import("@/features/cc/Passage"));
const AccueilEtudiant = lazy(() => import("@/features/accueil/AccueilEtudiant"));

// shortcut: maquettes de l'étape 1 (?maquette=…) ; chacune disparaît quand son écran réel existe.
const maquettes = {
  accueil: lazy(() => import("@/prototypes/Accueil")),
  cc: lazy(() => import("@/prototypes/Cc")),
  resultat: lazy(() => import("@/prototypes/Resultat")),
  salle: lazy(() => import("@/prototypes/Salle")),
  enseignant: lazy(() => import("@/prototypes/Enseignant")),
  "c-accueil": lazy(() => import("@/prototypes/directions/c/Accueil")),
  "c-resultat": lazy(() => import("@/prototypes/directions/c/Resultat")),
};

export default function App() {
  const nom = new URLSearchParams(location.search).get("maquette");
  const Maquette = nom && Object.hasOwn(maquettes, nom) ? maquettes[nom as keyof typeof maquettes] : null;
  if (Maquette) {
    return (
      <Suspense>
        <Maquette />
      </Suspense>
    );
  }
  return (
    <BrowserRouter>
      <Suspense>
        <Routes>
          <Route path="/connexion" element={<AvecSession><Connexion /></AvecSession>} />
          <Route
            path="/inscription"
            element={
              <AvecSession>
                <Inscription />
              </AvecSession>
            }
          />
          <Route path="/premier-mot-de-passe" element={<AvecSession><PremierMotDePasse /></AvecSession>} />
          <Route path="/statut" element={<Statut />} />
          <Route path="/" element={<Protege><AccueilSelonRole /></Protege>} />
          <Route path="/programme" element={<Protege><Programme /></Protege>} />
          <Route path="/emploi-du-temps" element={<Protege><EmploiDuTemps /></Protege>} />
          <Route path="/emploi-du-temps/planifier" element={<Protege roles={["chef_departement", "admin"]}><Planifier /></Protege>} />
          <Route path="/cours/:id" element={<Protege><ClasseVirtuelle /></Protege>} />
          <Route path="/presences" element={<Protege roles={["etudiant", "delegue"]}><MesPresences /></Protege>} />
          <Route path="/cc" element={<Protege roles={["etudiant", "delegue"]}><MesCC /></Protege>} />
          <Route path="/cc/:id" element={<Protege roles={["etudiant", "delegue"]}><Passage /></Protege>} />
          <Route path="/resultats" element={<Protege roles={["etudiant", "delegue"]}><MesResultats /></Protege>} />
          <Route path="/resultats/:id" element={<Protege roles={["etudiant", "delegue"]}><ResultatCC /></Protege>} />
          <Route path="/evaluations/:id" element={<Protege roles={["enseignant"]}><Correction /></Protege>} />
          <Route path="/evaluations" element={<Protege roles={["enseignant"]}><Evaluations /></Protege>} />
          <Route path="/scan/:id" element={<Protege roles={["etudiant", "delegue"]}><Scan /></Protege>} />
          <Route path="/grille" element={<Protege roles={["admin", "scolarite"]}><Grille /></Protege>} />
          <Route path="/justificatifs" element={<Protege roles={["scolarite", "admin"]}><Justificatifs /></Protege>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}

/** Attend de savoir si une session existe (cookie de rafraîchissement) avant d'afficher. */
function AvecSession({ children }: { children: ReactNode }) {
  const pret = useSession((s) => s.pret);
  useEffect(() => {
    if (!useSession.getState().pret) rafraichir();
  }, []);
  return pret ? children : null;
}

function Protege({ children, roles }: { children: ReactNode; roles?: string[] }) {
  const utilisateur = useSession((s) => s.utilisateur);
  const ici = useLocation();
  // Confort d'affichage seulement : le serveur vérifie les droits sur chaque route.
  const refuse = roles && utilisateur && !utilisateur.roles.some((r) => roles.includes(r));
  return (
    <AvecSession>
      {!utilisateur ? (
        <Navigate to="/connexion" replace state={{ retour: ici.pathname + ici.search }} />
      ) : refuse ? (
        <Navigate to="/" replace />
      ) : utilisateur.doit_changer_mdp ? (
        <Navigate to="/premier-mot-de-passe" replace />
      ) : utilisateur.inscription_statut === "en_attente" || utilisateur.inscription_statut === "refuse" ? (
        <EnAttente />
      ) : (
        children
      )}
    </AvecSession>
  );
}

function AccueilSelonRole() {
  const utilisateur = useSession((s) => s.utilisateur)!;
  switch (rolePrincipal(utilisateur)) {
    case "admin":
    case "scolarite":
      return <Comptes />;
    case "chef_departement":
    case "resp_filiere":
      return <AccueilResponsable />;
    default: // étudiant, délégué, enseignant
      return <AccueilEtudiant />;
  }
}

// Page technique de l'étape 0 (état de l'API), sans style.
function Statut() {
  const [status, setStatus] = useState<ApiStatus>("chargement");

  useEffect(() => {
    api
      .GET("/health")
      .then(({ data }) => setStatus(data?.status === "ok" ? "ok" : "injoignable"))
      .catch(() => setStatus("injoignable"));
  }, []);

  return (
    <main>
      <h1>EduSmart ENSPD</h1>
      <p role="status" data-status={status}>
        {statusLabel(status)}
      </p>
    </main>
  );
}
