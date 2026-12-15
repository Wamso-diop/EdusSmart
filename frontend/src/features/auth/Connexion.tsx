import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, Navigate, useLocation, useNavigate } from "react-router";
import { z } from "zod";
import { api, messageErreur } from "@/lib/api/client";
import { CadreAcces } from "./CadreAcces";
import { Alerte, Champ, ChampMotDePasse } from "./champs";
import { ouvrir, useSession } from "./session";

const schema = z.object({
  identifiant: z.string().trim().min(1, "Saisissez votre matricule ou votre e-mail."),
  mot_de_passe: z.string().min(1, "Saisissez votre mot de passe."),
});
type Saisie = z.infer<typeof schema>;

const HORS_LIGNE = "Pas de connexion internet. Vérifiez votre réseau, puis réessayez.";

export default function Connexion() {
  const navigate = useNavigate();
  // Retour à la page demandée avant la connexion (un QR code scanné, par exemple) ; chemins internes seulement.
  const demande = (useLocation().state as { retour?: string } | null)?.retour;
  const retour = demande && demande.startsWith("/") && !demande.startsWith("//") ? demande : "/";
  const utilisateur = useSession((s) => s.utilisateur);
  const [erreur, setErreur] = useState<string | null>(null);
  const [oubli, setOubli] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Saisie>({ resolver: zodResolver(schema) });

  if (utilisateur) return <Navigate to={retour} replace />;

  const envoyer = async (saisie: Saisie) => {
    setErreur(null);
    try {
      const { data, error } = await api.POST("/auth/connexion", { body: saisie });
      if (!data) return setErreur(messageErreur(error));
      ouvrir(data);
      navigate(data.utilisateur.doit_changer_mdp ? "/premier-mot-de-passe" : retour, { replace: true });
    } catch {
      setErreur(HORS_LIGNE);
    }
  };

  return (
    <CadreAcces
      aide={
        <>
          Nouvel étudiant ?{" "}
          <Link className="c-lien" to="/inscription">
            Créer mon compte
          </Link>
        </>
      }
    >
      <form className="c-champs" onSubmit={handleSubmit(envoyer)} noValidate>
        <h1>Connexion</h1>
        <p className="c-intro">Avec votre matricule ou votre e-mail et votre mot de passe.</p>
        {erreur && <Alerte id="c-erreur">{erreur}</Alerte>}
        <Champ
          label="Matricule ou e-mail"
          autoComplete="username"
          erreur={errors.identifiant?.message}
          aria-describedby={erreur ? "c-erreur" : undefined}
          aria-invalid={erreur ? true : undefined}
          {...register("identifiant")}
        />
        <ChampMotDePasse
          label="Mot de passe"
          autoComplete="current-password"
          erreur={errors.mot_de_passe?.message}
          aria-describedby={erreur ? "c-erreur" : undefined}
          aria-invalid={erreur ? true : undefined}
          lien={
            <button
              type="button"
              className="c-lien"
              aria-expanded={oubli}
              aria-controls="c-oubli"
              onClick={() => setOubli((o) => !o)}
            >
              Mot de passe oublié ?
            </button>
          }
          {...register("mot_de_passe")}
        />
        {oubli && (
          <p className="c-note" id="c-oubli">
            Adressez-vous à la scolarité avec votre carte d'étudiant : elle vous remettra un nouveau mot de passe
            provisoire.
          </p>
        )}
        <button className="m-btn m-btn--encre" type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Connexion…" : "Se connecter"}
        </button>
      </form>
    </CadreAcces>
  );
}
