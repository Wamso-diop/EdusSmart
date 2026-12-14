import os
import time

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import text

from app.core import db
from app.core.config import get_settings
from app.services.backup import list_backups

router = APIRouter(tags=["santé"])

BACKUP_MAX_AGE_S = 26 * 3600


class Health(BaseModel):
    status: str


class Ready(BaseModel):
    status: str  # ok | degrade | ko
    base: bool
    sauvegardes_ecriture: bool
    derniere_sauvegarde_h: float | None
    ia_configuree: bool
    avertissements: list[str]


@router.get("/health", response_model=Health)
def health() -> Health:
    """Le processus répond (n'interroge pas la base)."""
    return Health(status="ok")


@router.get("/ready", response_model=Ready, responses={503: {"model": Ready}})
def ready(response: Response) -> Ready:
    s = get_settings()
    warnings: list[str] = []

    try:
        with db.engine.connect() as con:
            con.execute(text("SELECT 1"))
        base_ok = True
    except Exception:
        base_ok = False

    try:
        s.backup_dir.mkdir(parents=True, exist_ok=True)
        writable = os.access(s.backup_dir, os.W_OK)
    except OSError:
        writable = False
    if not writable:
        warnings.append("dossier de sauvegarde non accessible en écriture")

    backups = list_backups(s.backup_dir)
    age_h = round((time.time() - backups[-1].stat().st_mtime) / 3600, 1) if backups else None
    if age_h is None:
        warnings.append("aucune sauvegarde pour l'instant")
    elif age_h * 3600 > BACKUP_MAX_AGE_S:
        warnings.append("dernière sauvegarde de plus de 26 h")

    # Les IA ne sont pas appelées ici : leur panne ne doit pas rendre l'app « non prête ».
    ia = bool(s.gemini_api_key or s.mistral_api_key or s.groq_api_key)
    if not ia:
        warnings.append("aucune clé IA configurée : fonctions IA indisponibles")

    status = "ko" if not base_ok else ("degrade" if warnings else "ok")
    if not base_ok:
        response.status_code = 503
    return Ready(
        status=status,
        base=base_ok,
        sauvegardes_ecriture=writable,
        derniere_sauvegarde_h=age_h,
        ia_configuree=ia,
        avertissements=warnings,
    )
