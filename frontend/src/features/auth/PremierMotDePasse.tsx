import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Navigate, useNavigate } from "react-router";
import type { z } from "zod";
import { api, messageErreur } from "@/lib/api/client";
import { CadreAcces } from "./CadreAcces";
import { Alerte, ChampMotDePasse } from "./champs";
import { LONGUEUR_MIN, schemaMotDePasse as schema } from "./regles";
import { deconnecter, ouvrir, useSession } from "./session";

type Saisie = z.infer<typeof schema>;

export default function PremierMotDePasse() {
  const navigate = useNavigate();
  const utilisateur = useSession((s) => s.utilisateur);
  const [erreur, setErreur] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Saisie>({ resolver: zodResolver(schema) });

  if (!utilisateur) return <Navigate to="/connexion" replace />;

  const envoyer = async ({ actuel, nouveau }: Saisie) => {
    setErreur(null);
    try {
      const { data, error } = await api.POST("/auth/mot-de-passe", { body: { actuel, nouveau } });
      if (!data) return setErreur(messageErreur(error));
      ouvrir(data);
      navigate("/", { replace: true });
    } catch {
      setErreur("Pas de connexion internet. Vérifiez votre réseau, puis réessayez.");
    }
  };

  return (
    <CadreAcces
      aide={
        <button type="button" className="c-lien" onClick={() => deconnecter().then(() => navigate("/connexion"))}>
          Se déconnecter
        </button>
      }
    >
      <form className="c-champs" onSubmit={handleSubmit(envoyer)} noValidate>
        <h1>Choisissez votre mot de passe</h1>
        <p className="c-intro">
          Bonjour {utilisateur.prenom || utilisateur.nom}. Remplacez le mot de passe provisoire remis par la scolarité par un
          mot de passe que vous seul connaissez.
        </p>
        {erreur && <Alerte id="m-erreur">{erreur}</Alerte>}
        <ChampMotDePasse
          label="Mot de passe provisoire"
          autoComplete="current-password"
          erreur={errors.actuel?.message}
          aria-describedby={erreur ? "m-erreur" : undefined}
          {...register("actuel")}
        />
        <ChampMotDePasse
          label="Nouveau mot de passe"
          autoComplete="new-password"
          indice={`${LONGUEUR_MIN} caractères au moins. Une phrase facile à retenir convient très bien.`}
          erreur={errors.nouveau?.message}
          aria-describedby={erreur ? "m-erreur" : undefined}
          {...register("nouveau")}
        />
        <ChampMotDePasse
          label="Confirmez le nouveau mot de passe"
          autoComplete="new-password"
          erreur={errors.confirmation?.message}
          {...register("confirmation")}
        />
        <button className="m-btn m-btn--encre" type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Enregistrement…" : "Enregistrer et continuer"}
        </button>
      </form>
    </CadreAcces>
  );
}
