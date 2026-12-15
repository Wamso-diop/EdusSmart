"""Notifications de chacun (calculées, voir services/notifications.py)."""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.deps import Courant, SessionDep
from app.services import notifications

router = APIRouter(tags=["notifications"])


class Notification(BaseModel):
    id: str
    titre: str
    texte: str
    lien: str
    quand: datetime


@router.get("/notifications", response_model=list[Notification])
def mes_notifications(moi: Courant, session: SessionDep) -> list[dict]:
    return notifications.pour(session, moi)
