from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class FilierePublique(BaseModel):
    id: int
    sigle: str | None
    nom: str
    niveau_min: int
    niveau_max: int


class DepartementPublic(BaseModel):
    id: int
    sigle: str | None
    nom: str
    filieres: list[FilierePublique]


class Inscription(BaseModel):
    matricule: str = Field(min_length=1, max_length=32)
    nom: str = Field(min_length=1, max_length=100)
    prenom: str = Field(min_length=1, max_length=100)
    email: EmailStr
    filiere_id: int
    niveau: int = Field(ge=1, le=5)
    mot_de_passe: str = Field(min_length=1, max_length=128)


class Demande(BaseModel):
    id: int
    matricule: str | None
    nom: str
    prenom: str
    email: str | None
    filiere_id: int | None
    filiere: str | None
    niveau: int | None
    statut: str
    cree_le: datetime
    motif_refus: str | None


class Refus(BaseModel):
    motif: str = Field(min_length=3, max_length=500)
