from pydantic import BaseModel, Field


class Erreur(BaseModel):
    code: str
    message: str


class ErreurReponse(BaseModel):
    detail: Erreur


class UtilisateurPublic(BaseModel):
    id: int
    matricule: str | None
    email: str | None
    nom: str
    prenom: str
    roles: list[str]
    doit_changer_mdp: bool
    inscription_statut: str | None = None  # en_attente | valide | refuse (inscription libre)
    motif_refus: str | None = None
    filiere_id: int | None = None
    niveau: int | None = None


class Connexion(BaseModel):
    identifiant: str = Field(min_length=1, max_length=254)  # matricule ou e-mail
    mot_de_passe: str = Field(min_length=1, max_length=128)


class SessionOuverte(BaseModel):
    jeton_acces: str
    expire_dans: int  # secondes
    utilisateur: UtilisateurPublic


class ChangementMotDePasse(BaseModel):
    actuel: str = Field(min_length=1, max_length=128)
    nouveau: str = Field(min_length=1, max_length=128)
