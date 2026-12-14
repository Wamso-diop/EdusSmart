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
