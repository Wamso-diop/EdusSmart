import { lazy, Suspense, useEffect, useState } from "react";
import { api } from "@/lib/api/client";
import { type ApiStatus, statusLabel } from "@/lib/api/status";

// shortcut: maquettes de l'étape 1 (?maquette=…), chargées à la demande ; à retirer quand les vraies routes existent.
const maquettes = {
  accueil: lazy(() => import("@/prototypes/Accueil")),
  connexion: lazy(() => import("@/prototypes/Connexion")),
  cc: lazy(() => import("@/prototypes/Cc")),
  resultat: lazy(() => import("@/prototypes/Resultat")),
  salle: lazy(() => import("@/prototypes/Salle")),
  enseignant: lazy(() => import("@/prototypes/Enseignant")),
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
  return <Statut />;
}

// Page provisoire de l'étape 0, sans style.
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
