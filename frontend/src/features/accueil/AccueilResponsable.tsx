import { Coquille } from "@/prototypes/Coquille";
import { useSession } from "@/features/auth/session";

/** Responsable de filière et chef de département : leur espace arrive avec le référentiel (étape 3)
 * et l'emploi du temps (étape 4). */
export default function AccueilResponsable() {
  const u = useSession((s) => s.utilisateur);
  const chef = u?.roles.includes("chef_departement");
  return (
    <Coquille actif="Accueil" role="gestion">
      <div className="m-salut">
        <h1>Bonjour, {u?.prenom || u?.nom}</h1>
        <p>
          {chef
            ? "Votre espace de département ouvrira avec le référentiel des filières et l'emploi du temps."
            : "Votre espace de filière ouvrira avec le référentiel des filières et la validation des notes."}
        </p>
      </div>
    </Coquille>
  );
}
