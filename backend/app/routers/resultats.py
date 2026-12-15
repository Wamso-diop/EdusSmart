"""Résultats des CC (SPEC F8) : vue de l'étudiant après publication, statistiques enseignant."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.deps import SessionDep, exige_role
from app.models import Utilisateur
from app.routers.evaluations import TypeQuestion, Valeur
from app.routers.seances import _ERREURS, _http
from app.services import evaluations, resultats
from app.services.seances import ErreurSeance

router = APIRouter(tags=["résultats"])
Etudiant = Annotated[Utilisateur, Depends(exige_role("etudiant", "delegue"))]
Enseignant = Annotated[Utilisateur, Depends(exige_role("enseignant"))]


class QuestionStat(BaseModel):
    id: int
    enonce: str
    type: TypeQuestion
    chapitre: str | None
    max: float
    copies: int
    reussite: float | None  # de 0 à 1


class Statistiques(BaseModel):
    effectif: int
    total: float
    moyenne: float | None
    mediane: float | None
    meilleure: float | None
    plus_basse: float | None
    repartition: list[int]  # 10 tranches égales, de 0 au total
    questions: list[QuestionStat]


@router.get(
    "/evaluations/{evaluation_id}/statistiques", response_model=Statistiques, responses=_ERREURS
)
def statistiques(evaluation_id: int, moi: Enseignant, session: SessionDep):
    """Statistiques provisoires tant que les résultats ne sont pas publiés."""
    try:
        e = evaluations.sienne(session, moi, evaluation_id)
    except ErreurSeance as err:
        raise _http(err) from None
    return resultats.statistiques(session, e)


class MonResultat(BaseModel):
    evaluation_id: int
    titre: str
    ec_intitule: str
    ouverture: datetime
    note: float | None  # None : aucune copie remise
    total: float
    moyenne: float | None
    effectif: int


@router.get("/resultats/moi", response_model=list[MonResultat])
def mes_resultats(moi: Etudiant, session: SessionDep):
    sortie = []
    for e, ec, t in resultats.publies(session, moi):
        s = resultats.statistiques(session, e)
        sortie.append(
            MonResultat(
                evaluation_id=e.id,
                titre=e.titre,
                ec_intitule=ec.intitule,
                ouverture=e.ouverture,
                note=t.note if t else None,
                total=s["total"],
                moyenne=s["moyenne"],
                effectif=s["effectif"],
            )
        )
    return sorted(sortie, key=lambda r: r.ouverture, reverse=True)


class ChoixCorrige(BaseModel):
    id: int
    texte: str
    correct: bool


class QuestionResultat(BaseModel):
    id: int
    type: TypeQuestion
    enonce: str
    chapitre: str | None
    max: float
    points: float
    reponse: Valeur
    choix: list[ChoixCorrige]
    attendus: list[str]
    tolerance: float | None


class Resultat(BaseModel):
    evaluation_id: int
    titre: str
    ec_code: str
    ec_intitule: str
    ouverture: datetime
    valide_par: str
    note: float | None
    rang: int | None
    statut: Literal["notee", "sans_copie"]
    stats: Statistiques
    questions: list[QuestionResultat]


@router.get("/resultats/{evaluation_id}", response_model=Resultat, responses=_ERREURS)
def resultat(evaluation_id: int, moi: Etudiant, session: SessionDep):
    try:
        x = resultats.detail(session, moi, evaluation_id)
    except ErreurSeance as err:
        raise _http(err) from None
    e, ec, t = x["evaluation"], x["ec"], x["copie"]
    prof = session.get(Utilisateur, e.cree_par)
    return Resultat(
        evaluation_id=e.id,
        titre=e.titre,
        ec_code=ec.code,
        ec_intitule=ec.intitule,
        ouverture=e.ouverture,
        valide_par=f"{prof.prenom} {prof.nom}".strip() if prof else "l'enseignant",
        note=t.note if t else None,
        rang=x.get("rang"),
        statut="notee" if t else "sans_copie",
        stats=x["stats"],
        questions=x["questions"],
    )
