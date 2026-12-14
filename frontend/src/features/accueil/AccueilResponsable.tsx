import { Coquille } from "@/prototypes/Coquille";
import { useSession } from "@/features/auth/session";
import { Demandes } from "@/features/inscriptions/Demandes";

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
            : "Validez ici les inscriptions des étudiants de votre filière. Le suivi des notes viendra ensuite."}
        </p>
      </div>
      {u?.roles.includes("resp_filiere") && <Demandes />}
    </Coquille>
  );
}
