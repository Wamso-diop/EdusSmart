from pydantic import BaseModel, Field


class LigneRapport(BaseModel):
    numero: int
    matricule: str | None
    nom: str
    prenom: str
    email: str | None
    roles: list[str]
    erreurs: list[str]


class RapportImport(BaseModel):
    valide: bool
    total: int
    lignes: list[LigneRapport]


class ResultatImport(BaseModel):
    crees: int
    nom_fichier: str
    fiche_xlsx_base64: (
        str  # remise une seule fois : les mots de passe provisoires ne sont pas gardés
    )


class DemandeReinitialisation(BaseModel):
    identifiant: str = Field(min_length=1, max_length=254)  # matricule ou e-mail


class Reinitialisation(BaseModel):
    matricule: str | None
    email: str | None
    nom: str
    prenom: str
    mot_de_passe_provisoire: str
