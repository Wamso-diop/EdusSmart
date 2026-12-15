import { useState, type FormEvent } from "react";
import { CheckCircle, FileXls, Key, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { useSession } from "@/features/auth/session";
import { Coquille } from "@/prototypes/Coquille";
import { Responsables } from "@/features/responsables/Responsables";
import "./comptes.css";

type Rapport = components["schemas"]["RapportImport"];
type Resultat = components["schemas"]["ResultatImport"];
type Reinit = components["schemas"]["Reinitialisation"];

const HORS_LIGNE = "Pas de connexion internet. Vérifiez votre réseau, puis réessayez.";

function telecharger({ fiche_xlsx_base64, nom_fichier }: Resultat) {
  const octets = Uint8Array.from(atob(fiche_xlsx_base64), (c) => c.charCodeAt(0));
  const url = URL.createObjectURL(
    new Blob([octets], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }),
  );
  const a = Object.assign(document.createElement("a"), { href: url, download: nom_fichier });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000); // laisse le temps au téléchargement de partir
}

async function envoyer(fichier: File, apercu: boolean) {
  return api.POST("/comptes/import", {
    params: { query: { apercu } },
    body: { fichier: fichier as unknown as string },
    bodySerializer: () => {
      const donnees = new FormData();
      donnees.append("fichier", fichier);
      return donnees;
    },
  });
}

/** Accueil de la scolarité et de l'administrateur : comptes (SPEC F1). */
export default function Comptes() {
  const admin = useSession((s) => s.utilisateur?.roles.includes("admin"));
  return (
    <Coquille actif="Accueil" role="gestion">
      <div className="m-salut">
        <h1>Comptes</h1>
        <p>Créez les comptes à partir d'un fichier Excel et remettez les mots de passe provisoires.</p>
      </div>
      <div className="k-grille">
        <Import />
        <Reinitialisation />
      </div>
      {admin && <Responsables />}
      {admin && <Responsables genre="departements" />}
    </Coquille>
  );
}

function Import() {
  const admin = useSession((s) => s.utilisateur?.roles.includes("admin"));
  const [fichier, setFichier] = useState<File | null>(null);
  const [rapport, setRapport] = useState<Rapport | null>(null);
  const [resultat, setResultat] = useState<Resultat | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [occupe, setOccupe] = useState(false);

  const choisir = (f: File | null) => {
    setFichier(f);
    setRapport(null);
    setResultat(null);
    setErreur(null);
  };

  const executer = async (apercu: boolean) => {
    if (!fichier) return;
    setOccupe(true);
    setErreur(null);
    try {
      const { data, error, response } = await envoyer(fichier, apercu);
      if (response.status === 422 && error && "lignes" in error) setRapport(error as Rapport);
      else if (!data) setErreur(messageErreur(error));
      else if ("crees" in data) {
        setResultat(data);
        setRapport(null);
        telecharger(data);
      } else setRapport(data);
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setOccupe(false);
    }
  };

  const anomalies = rapport?.lignes.filter((l) => l.erreurs.length) ?? [];

  return (
    <section className="m-carte k-import" aria-labelledby="import-titre">
      <h2 id="import-titre">Importer des comptes</h2>
      <p className="m-sec">
        Un classeur .xlsx, une ligne par personne, avec les colonnes matricule, nom, prénom, e-mail (facultatif) et
        rôles, séparés par des virgules :{" "}
        {admin
          ? "etudiant, delegue, enseignant, resp_filiere, chef_departement, scolarite, admin."
          : "etudiant ou delegue. Les comptes du personnel sont créés par l'administrateur."}{" "}
        Le matricule est obligatoire pour un étudiant.
      </p>

      <form
        className="k-formulaire"
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          executer(true);
        }}
      >
        <label className="k-fichier k-depot">
          <FileXls aria-hidden="true" />
          <span>{fichier ? fichier.name : "Choisir le fichier Excel"}</span>
          <span className="k-depot__aide">{fichier ? "Choisir un autre fichier" : "ou déposez-le ici, au format .xlsx"}</span>
          <input
            type="file"
            accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            onChange={(e) => choisir(e.target.files?.[0] ?? null)}
          />
        </label>
        <button className="m-btn m-btn--trait" type="submit" disabled={!fichier || occupe}>
          Vérifier le fichier
        </button>
      </form>

      <div aria-live="polite">
        {erreur && (
          <p className="k-message k-message--erreur" role="alert">
            <WarningCircle weight="fill" aria-hidden="true" />
            {erreur}
          </p>
        )}

        {rapport && !rapport.valide && (
          <div className="k-rapport">
            <p className="k-message k-message--erreur">
              <WarningCircle weight="fill" aria-hidden="true" />
              {anomalies.length} ligne{anomalies.length > 1 ? "s" : ""} sur {rapport.total} à corriger dans le fichier.
              Aucun compte n'est créé tant qu'il reste une anomalie.
            </p>
            <ul className="k-anomalies">
              {anomalies.map((l) => (
                <li key={l.numero}>
                  <span className="k-anomalies__num">Ligne {l.numero}</span>
                  <p>{[l.matricule, l.prenom, l.nom].filter(Boolean).join(" ")}</p>
                  <p className="m-sec">{l.erreurs.join(" ")}</p>
                </li>
              ))}
            </ul>
          </div>
        )}

        {rapport?.valide && (
          <div className="k-rapport">
            <p className="k-message">
              <CheckCircle weight="fill" aria-hidden="true" />
              {rapport.total} compte{rapport.total > 1 ? "s" : ""} prêt{rapport.total > 1 ? "s" : ""} à être créé
              {rapport.total > 1 ? "s" : ""}. Aucune anomalie.
            </p>
            <button className="m-btn m-btn--encre" onClick={() => executer(false)} disabled={occupe}>
              Créer les {rapport.total} comptes
            </button>
          </div>
        )}

        {resultat && (
          <div className="k-rapport">
            <p className="k-message">
              <CheckCircle weight="fill" aria-hidden="true" />
              {resultat.crees} compte{resultat.crees > 1 ? "s" : ""} créé{resultat.crees > 1 ? "s" : ""}. La fiche des
              mots de passe provisoires est téléchargée.
            </p>
            <p className="m-sec">
              Elle n'est remise qu'une fois et n'est pas conservée par EduSmart : imprimez-la ou rangez-la en lieu sûr,
              puis remettez à chacun son mot de passe.
            </p>
            <button className="m-btn m-btn--trait" onClick={() => telecharger(resultat)}>
              Télécharger à nouveau la fiche
            </button>
          </div>
        )}
      </div>
    </section>
  );
}

function Reinitialisation() {
  const [identifiant, setIdentifiant] = useState("");
  const [resultat, setResultat] = useState<Reinit | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [occupe, setOccupe] = useState(false);

  const envoyerDemande = async (e: FormEvent) => {
    e.preventDefault();
    if (!identifiant.trim()) return setErreur("Saisissez un matricule ou un e-mail.");
    setOccupe(true);
    setErreur(null);
    setResultat(null);
    try {
      const { data, error } = await api.POST("/comptes/reinitialiser", { body: { identifiant } });
      if (data) setResultat(data);
      else setErreur(messageErreur(error));
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setOccupe(false);
    }
  };

  return (
    <section className="m-carte k-reinit" aria-labelledby="reinit-titre">
      <h2 id="reinit-titre">Mot de passe oublié</h2>
      <p className="m-sec">
        Après avoir vérifié l'identité de la personne, donnez-lui un nouveau mot de passe provisoire. Ses sessions
        ouvertes sont fermées.
      </p>
      <form className="k-formulaire" onSubmit={envoyerDemande} noValidate>
        <label className="k-champ">
          <span>Matricule ou e-mail</span>
          <input
            value={identifiant}
            onChange={(e) => setIdentifiant(e.target.value)}
            autoCapitalize="none"
            spellCheck={false}
            aria-invalid={erreur ? true : undefined}
            aria-describedby={erreur ? "reinit-erreur" : undefined}
          />
        </label>
        <button className="m-btn m-btn--trait" type="submit" disabled={occupe}>
          <Key aria-hidden="true" />
          Réinitialiser
        </button>
      </form>
      <div aria-live="polite">
        {erreur && (
          <p className="k-message k-message--erreur" role="alert" id="reinit-erreur">
            <WarningCircle weight="fill" aria-hidden="true" />
            {erreur}
          </p>
        )}
        {resultat && (
          <div className="k-rapport">
            <p className="k-message">
              <CheckCircle weight="fill" aria-hidden="true" />
              Nouveau mot de passe provisoire pour {resultat.prenom} {resultat.nom}
            </p>
            <p className="k-mdp">{resultat.mot_de_passe_provisoire}</p>
            <p className="m-sec">
              À remettre en main propre. Il sera demandé d'en choisir un autre à la première connexion.
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
