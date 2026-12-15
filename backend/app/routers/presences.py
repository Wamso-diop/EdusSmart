"""Présences (SPEC F5) : l'étudiant consulte les siennes."""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import col, select

from app.core.deps import Courant, SessionDep
from app.models import EC, Presence, Seance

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
