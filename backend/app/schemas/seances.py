from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field


class ClasseChoisie(BaseModel):
    filiere_id: int
    niveau: int = Field(ge=1, le=5)


class SeanceCreation(BaseModel):
    ec_id: int
    type: Literal["CM", "TD", "TP"]
    enseignant_id: int
    classes: list[ClasseChoisie] = Field(min_length=1, max_length=10)
    debut: AwareDatetime  # avec fuseau : jamais d'ambiguïté sur l'heure de Douala
    fin: AwareDatetime
    mode: Literal["en_ligne", "salle", "hybride"]
    salle: str | None = Field(default=None, max_length=60)


class Report(BaseModel):
    debut: AwareDatetime
    fin: AwareDatetime
    motif: str = Field(min_length=3, max_length=300)


class Annulation(BaseModel):
    motif: str = Field(min_length=3, max_length=300)


class ClasseSeance(BaseModel):
    id: int
    filiere: str
    niveau: int


class SeancePublique(BaseModel):
    id: int
    ec_id: int
    ec_code: str
    ec_intitule: str
    type: str
    enseignant: str
    debut: AwareDatetime
    fin: AwareDatetime
    mode: str
    salle: str | None
    statut: str
    motif: str | None
    jitsi_room: str | None
    classes: list[ClasseSeance]


class EnseignantChoix(BaseModel):
    """Pour le formulaire de planification : ni e-mail ni matricule, inutiles au choix."""

    id: int
    nom: str
    prenom: str


class HeuresEC(BaseModel):
    ec_id: int
    code: str
    intitule: str
    semestre: int
    type: str
    prevu: float
    realise: float
    planifie: float


class Salle(BaseModel):
    """Ce qu'il faut à la page de cours ; la salle Jitsi n'est donnée qu'une fois ouverte."""

    seance: SeancePublique
    role: Literal["enseignant", "etudiant"]
    domaine: str
    salle: str | None
    nom_affiche: str


class CodeQR(BaseModel):
    jeton: str
    expire_dans: int


class Scan(BaseModel):
    jeton: str = Field(min_length=1, max_length=64)


class ScanEnregistre(BaseModel):
    arrive_a: AwareDatetime
