from pydantic import BaseModel, Field

from app.services.import_grille import LIGNES_MAX, LigneGrille


class Grille(BaseModel):
    lignes: list[LigneGrille] = Field(min_length=1, max_length=LIGNES_MAX)


class RapportGrille(BaseModel):
    valide: bool
    lignes: list[LigneGrille]


class BilanGrille(BaseModel):
    ue: int
    ec: int
    liens: int


class ECPublic(BaseModel):
    id: int
    code: str
    intitule: str
    cm: float
    td: float
    tp: float
    tpe: float
    th: float
    credits: float
    filieres: int  # nombre de filières qui partagent cet EC (mutualisation)


class UEPublique(BaseModel):
    id: int
    semestre: int
    code: str
    intitule: str
    credits: float
    centre_interet: str | None
    ecs: list[ECPublic]
