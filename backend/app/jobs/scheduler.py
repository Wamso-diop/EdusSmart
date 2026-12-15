import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import Settings
from app.services.backup import create_backup

log = logging.getLogger("edusmart.jobs")


def daily_backup(settings: Settings) -> None:
    try:
        path = create_backup(settings.sqlite_path, settings.backup_dir, settings.backup_keep)
        log.info("sauvegarde ok", extra={"extra_fields": {"fichier": path.name}})
    except Exception:
        log.exception("sauvegarde en échec")


def cloture_seances() -> None:
    from sqlmodel import Session

    from app.core import db
    from app.services import deroulement

    try:
        with Session(db.engine) as session:
            n = deroulement.cloturer_oubliees(session)
        if n:
            log.info("séances closes", extra={"extra_fields": {"nombre": n}})
    except Exception:
        log.exception("clôture des séances en échec")


def start_scheduler(settings: Settings) -> BackgroundScheduler:
    # shortcut: planificateur dans le process web, valable avec un seul worker uvicorn ;
    # passer à un conteneur dédié si on lance plusieurs workers.
    scheduler = BackgroundScheduler(timezone="Africa/Douala")
    if settings.est_sqlite:  # Postgres (Supabase) a ses propres sauvegardes
        scheduler.add_job(
            daily_backup, "cron", hour=settings.backup_hour, args=[settings], id="daily_backup"
        )
    scheduler.add_job(cloture_seances, "interval", minutes=5, id="cloture_seances")
    scheduler.start()
    return scheduler
