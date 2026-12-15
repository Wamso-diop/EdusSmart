"""Présences (SPEC F5) : l'étudiant consulte les siennes ; le suivi voit les alertes d'absences."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlmodel import col, select

from app.core.config import get_settings
from app.core.deps import Courant, SessionDep
from app.models import EC, Presence, Seance
from app.routers.seances import _ERREURS, Suivi, _http
from app.services import presence, seances

router = APIRouter(prefix="/presences", tags=["presences"])


class MaPresence(BaseModel):
    seance_id: int
    ec_id: int
    ec_code: str
    ec_intitule: str
    type: str
    debut: datetime
    fin: datetime
    statut: str
    taux: float
    minutes_actives: float


@router.get("/moi", response_model=list[MaPresence])
def mes_presences(moi: Courant, session: SessionDep) -> list[MaPresence]:
    """Ses propres présences, de la plus récente à la plus ancienne (chacun ne voit que soi)."""
    lignes = session.exec(
        select(Presence, Seance, EC)
        .join(Seance, col(Seance.id) == Presence.seance_id)
        .join(EC, col(EC.id) == Seance.ec_id)
        .where(Presence.etudiant_id == moi.id)
        .order_by(col(Seance.debut_reel).desc())
    ).all()
    return [
        MaPresence(
            seance_id=s.id,
            ec_id=e.id,
            ec_code=e.code,
            ec_intitule=e.intitule,
            type=s.type,
            debut=s.debut_reel,
            fin=s.fin_reelle,
            statut=p.statut,
            taux=p.taux,
            minutes_actives=p.minutes_actives,
        )  # fmt: skip
        for p, s, e in lignes
    ]


class Regles(BaseModel):
    seuil_presence: int
    seuil_absences: int


@router.get("/regles", response_model=Regles)
def regles(_: Courant) -> Regles:
    """Règles de l'école appliquées par le calcul : l'interface les affiche sans les recopier."""
    return Regles(seuil_presence=presence.SEUIL, seuil_absences=get_settings().seuil_absences)


class AlerteAbsences(BaseModel):
    etudiant_id: int
    nom: str
    prenom: str
    matricule: str | None
    ec_id: int
    ec_code: str
    ec_intitule: str
    absences: int


@router.get("/alertes", response_model=list[AlerteAbsences], responses=_ERREURS)
def alertes(
    acteur: Suivi,
    session: SessionDep,
    filiere_id: Annotated[int, Query()],
    niveau: Annotated[int, Query(ge=1, le=5)],
) -> list[AlerteAbsences]:
    """Étudiants de la classe au-delà du seuil d'absences non justifiées dans un EC."""
    try:
        lignes = seances.alertes_absences(session, acteur, filiere_id, niveau)
    except seances.ErreurSeance as e:
        raise _http(e) from e
    return [
        AlerteAbsences(
            etudiant_id=u.id,
            nom=u.nom,
            prenom=u.prenom,
            matricule=u.matricule,
            ec_id=e.id,
            ec_code=e.code,
            ec_intitule=e.intitule,
            absences=n,
        )  # fmt: skip
        for u, e, n in lignes
    ]
