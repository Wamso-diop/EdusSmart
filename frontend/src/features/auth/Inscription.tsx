import { useEffect, useId, useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { At, Check, User } from "@phosphor-icons/react";
import { Link, Navigate, useNavigate } from "react-router";
import { z } from "zod";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { CadreAcces } from "./CadreAcces";
import { Alerte, Champ, ChampMotDePasse } from "./champs";
import { LONGUEUR_MIN } from "./regles";
import { ouvrir, useSession } from "./session";

type Departement = components["schemas"]["DepartementPublic"];

const schema = z
  .object({
    matricule: z.string().trim().min(1, "Saisissez votre matricule."),
    nom: z.string().trim().min(1, "Saisissez votre nom."),
    prenom: z.string().trim().min(1, "Saisissez votre prénom."),
    email: z.email("Adresse e-mail invalide."),
    filiere_id: z.coerce.number<string>().int().positive("Choisissez votre filière."),
    niveau: z.coerce.number<string>().int().min(1, "Choisissez votre niveau.").max(5),
    mot_de_passe: z.string().min(LONGUEUR_MIN, `Au moins ${LONGUEUR_MIN} caractères.`).max(128),
    confirmation: z.string(),
  })
  .refine((s) => s.mot_de_passe === s.confirmation, {
    path: ["confirmation"],
    message: "Les deux mots de passe ne sont pas identiques.",
  });
type Saisie = z.input<typeof schema>;
type Valide = z.output<typeof schema>;

// Deux champs par étape : la page tient sans défilement, même à 360 px.
const ETAPES = [
  { titre: "Vos identifiants", champs: ["matricule", "email"] },
  { titre: "Votre identité", champs: ["nom", "prenom"] },
  { titre: "Votre filière", champs: ["filiere_id", "niveau"] },
  { titre: "Votre mot de passe", champs: ["mot_de_passe", "confirmation"] },
] as const;

export default function Inscription() {
  const navigate = useNavigate();
  const utilisateur = useSession((s) => s.utilisateur);
  const [departements, setDepartements] = useState<Departement[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [etape, setEtape] = useState(0);
  const derniere = etape === ETAPES.length - 1;
  const idFiliere = useId();
  const idNiveau = useId();
  const {
    register,
    handleSubmit,
    control,
    setValue,
    getValues,
    trigger,
    setFocus,
    formState: { errors, isSubmitting },
  } = useForm<Saisie, unknown, Valide>({ resolver: zodResolver(schema) });

  const filiereChoisie = useWatch({ control, name: "filiere_id" });
  // Niveaux 1 et 2 : tronc commun ; niveaux 3 à 5 : filière de spécialité.
  const filieres = departements?.flatMap((d) => d.filieres) ?? [];
  const troncs = filieres.filter((f) => f.niveau_min === 1);
  const choisie = filieres.find((f) => String(f.id) === String(filiereChoisie ?? ""));
  const niveaux = choisie
    ? Array.from({ length: choisie.niveau_max - choisie.niveau_min + 1 }, (_, i) => choisie.niveau_min + i)
    : [];
  const [min, max] = [choisie?.niveau_min, choisie?.niveau_max];
  useEffect(() => {
    // Changement de filière : un niveau hors de ses niveaux est effacé.
    const n = Number(getValues("niveau"));
    if (min && max && n && (n < min || n > max)) setValue("niveau", "");
  }, [min, max, getValues, setValue]);

  useEffect(() => {
    api
      .GET("/referentiel/filieres")
      .then(({ data }) => setDepartements(data ?? []))
      .catch(() => setErreur("Pas de connexion internet : la liste des filières n'a pas pu être chargée."));
  }, []);

  useEffect(() => {
    if (etape > 0) setFocus(ETAPES[etape].champs[0]);
  }, [etape, setFocus]);

  if (utilisateur) return <Navigate to="/" replace />;

  const continuer = async () => {
    if (await trigger([...ETAPES[etape].champs])) setEtape(etape + 1);
  };

  const envoyer = async (saisie: Valide) => {
    const { matricule, nom, prenom, email, filiere_id, niveau, mot_de_passe } = saisie;
    const corps = { matricule, nom, prenom, email, filiere_id, niveau, mot_de_passe };
    setErreur(null);
    try {
      const { data, error } = await api.POST("/auth/inscription", { body: corps });
      if (!data) return setErreur(messageErreur(error));
      ouvrir(data);
      navigate("/", { replace: true });
    } catch {
      setErreur("Pas de connexion internet. Vérifiez votre réseau, puis réessayez.");
    }
  };

  return (
    <CadreAcces
      compact
      aide={
        <>
          Déjà inscrit ? <Link className="c-lien" to="/connexion">Se connecter</Link>
        </>
      }
    >
      <form className="c-champs" noValidate
        onSubmit={derniere ? handleSubmit(envoyer) : (e) => { e.preventDefault(); void continuer(); }}>
        <h1>Créer mon compte</h1>
        <nav className="c-etapes" aria-label="Étapes de l'inscription">
          <ol className="c-pas">
            {ETAPES.map((e, i) => {
              const etat = i < etape ? "fait" : i === etape ? "actuel" : "a-venir";
              return (
                <li key={e.titre} data-etat={etat} aria-current={i === etape ? "step" : undefined}>
                  {i < etape ? (
                    <button type="button" className="c-pas__rond" onClick={() => setEtape(i)}
                      aria-label={`Revenir à l'étape ${i + 1} : ${e.titre.toLowerCase()}`}>
                      <Check weight="bold" aria-hidden="true" />
                    </button>
                  ) : (
                    <span className="c-pas__rond">
                      <span className="sr-only">Étape </span>{i + 1}
                      {i > etape && <span className="sr-only"> : {e.titre.toLowerCase()}, à venir</span>}
                    </span>
                  )}
                </li>
              );
            })}
          </ol>
          <p className="c-pas__titre" aria-live="polite">
            <span>Étape {etape + 1} sur {ETAPES.length}</span> {ETAPES[etape].titre}
          </p>
        </nav>
        {erreur && <Alerte id="i-erreur">{erreur}</Alerte>}

        {etape === 0 && <>
          <Champ label="Matricule" autoComplete="username" erreur={errors.matricule?.message} {...register("matricule")} />
          <Champ label="E-mail" icone={At} type="email" autoComplete="email" inputMode="email"
            erreur={errors.email?.message} {...register("email")} />
        </>}
        {etape === 1 && <>
          <Champ label="Nom" icone={User} autoComplete="family-name" autoCapitalize="words"
            erreur={errors.nom?.message} {...register("nom")} />
          <Champ label="Prénom" icone={User} autoComplete="given-name" autoCapitalize="words"
            erreur={errors.prenom?.message} {...register("prenom")} />
        </>}
        {etape === 2 && <>

        <div className="c-champ">
          <label htmlFor={idFiliere}>Filière</label>
          <select id={idFiliere} className="c-liste" defaultValue="" aria-invalid={errors.filiere_id ? true : undefined}
            aria-describedby={errors.filiere_id ? `${idFiliere}-e` : undefined} {...register("filiere_id")}>
            <option value="" disabled>
              {departements ? "Choisir dans la liste" : "Chargement…"}
            </option>
            {troncs.map((f) => (
              <option key={f.id} value={f.id}>
                {f.nom} (niveaux 1 et 2)
              </option>
            ))}
            {departements?.filter((d) => d.filieres.some((f) => f.niveau_min > 1)).map((d) => (
              <optgroup key={d.id} label={d.nom}>
                {d.filieres.filter((f) => f.niveau_min > 1).map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.sigle ? `${f.nom} (${f.sigle})` : f.nom}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          {errors.filiere_id && <p className="c-erreur-champ" id={`${idFiliere}-e`}>Choisissez votre filière.</p>}
        </div>

        <div className="c-champ">
          <label htmlFor={idNiveau}>Niveau</label>
          <select id={idNiveau} className="c-liste" defaultValue="" disabled={!choisie}
            aria-invalid={errors.niveau ? true : undefined}
            aria-describedby={errors.niveau ? `${idNiveau}-e` : undefined} {...register("niveau")}>
            <option value="" disabled>{choisie ? "Choisir" : "Choisissez d'abord la filière"}</option>
            {niveaux.map((n) => (
              <option key={n} value={n}>Niveau {n}</option>
            ))}
          </select>
          {errors.niveau && <p className="c-erreur-champ" id={`${idNiveau}-e`}>Choisissez votre niveau.</p>}
        </div>
        </>}

        {derniere && <>
        <ChampMotDePasse label="Mot de passe" autoComplete="new-password"
          indice={`${LONGUEUR_MIN} caractères au moins. Une phrase facile à retenir convient très bien.`}
          erreur={errors.mot_de_passe?.message} {...register("mot_de_passe")} />
        <ChampMotDePasse label="Confirmez le mot de passe" autoComplete="new-password"
          erreur={errors.confirmation?.message} {...register("confirmation")} />
        </>}

        <div className="c-actions">
          {etape > 0 && (
            <button className="m-btn m-btn--trait" type="button" onClick={() => setEtape(etape - 1)}>
              Retour
            </button>
          )}
          <button className="m-btn m-btn--encre" type="submit" disabled={isSubmitting}>
            {derniere ? (isSubmitting ? "Création…" : "Créer mon compte") : "Continuer"}
          </button>
        </div>
        {etape === 0 && (
          <p className="c-indice">Le responsable de votre filière validera votre inscription.</p>
        )}
      </form>
    </CadreAcces>
  );
}
