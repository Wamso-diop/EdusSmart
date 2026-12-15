"""Contrôle continu (SPEC F7) : banque de questions de l'EC."""

import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.deps import SessionDep, exige_role
from app.models import Utilisateur
from app.routers.seances import _ERREURS, _http
from app.services import banque
from app.services.seances import ErreurSeance

router = APIRouter(tags=["controle continu"])
Enseignant = Annotated[Utilisateur, Depends(exige_role("enseignant"))]
TypeQuestion = Literal[
    "qcm_unique", "vrai_faux", "qcm_multiple", "courte_texte", "courte_nombre", "redigee"
]


class ChoixSaisi(BaseModel):
    texte: str = Field(max_length=1000)
    correct: bool = False


class QuestionCreation(BaseModel):
    type: TypeQuestion
    enonce: str = Field(max_length=4000)
    bareme: float = Field(1.0, gt=0, le=100)
    chapitre: str | None = Field(None, max_length=120)
    difficulte: int = Field(2, ge=1, le=3)
    tolerance: float | None = Field(None, ge=0)
    negatifs: bool = False
    choix: list[ChoixSaisi] = Field(default_factory=list, max_length=10)
    attendus: list[str] = Field(default_factory=list, max_length=10)


class ChoixPublic(BaseModel):
    id: int
    texte: str
    correct: bool


class QuestionPublique(BaseModel):
    id: int
    type: TypeQuestion
    enonce: str
    bareme: float
    chapitre: str | None
    difficulte: int
    tolerance: float | None
    negatifs: bool
    genere_par_ia: bool
    choix: list[ChoixPublic]
    attendus: list[str]


def _publique(q, choix) -> QuestionPublique:
    return QuestionPublique(
        **q.model_dump(exclude={"attendus_json"}),
        choix=[ChoixPublic(**c.model_dump()) for c in choix],
        attendus=json.loads(q.attendus_json or "[]"),
    )


@router.get("/ecs/{ec_id}/questions", response_model=list[QuestionPublique], responses=_ERREURS)
def questions(ec_id: int, moi: Enseignant, session: SessionDep):
    try:
        return [_publique(q, c) for q, c in banque.lister(session, moi, ec_id)]
    except ErreurSeance as e:
        raise _http(e) from None


@router.post(
    "/ecs/{ec_id}/questions", response_model=QuestionPublique, status_code=201, responses=_ERREURS
)
def creer_question(ec_id: int, corps: QuestionCreation, moi: Enseignant, session: SessionDep):
    d = banque.Donnees(
        **corps.model_dump(exclude={"choix"}), choix=[(c.texte, c.correct) for c in corps.choix]
    )
    try:
        q = banque.creer(session, moi, ec_id, d)
    except ErreurSeance as e:
        raise _http(e) from None
    return next(_publique(x, c) for x, c in banque.lister(session, moi, ec_id) if x.id == q.id)


@router.delete("/questions/{question_id}", status_code=204, responses=_ERREURS)
def supprimer_question(question_id: int, moi: Enseignant, session: SessionDep) -> None:
    try:
        banque.supprimer(session, moi, question_id)
    except ErreurSeance as e:
        raise _http(e) from None
