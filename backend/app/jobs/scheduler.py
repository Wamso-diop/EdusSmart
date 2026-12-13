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


def start_scheduler(settings: Settings) -> BackgroundScheduler:
    # shortcut: planificateur dans le process web, valable avec un seul worker uvicorn ;
    # passer à un conteneur dédié si on lance plusieurs workers.
    scheduler = BackgroundScheduler(timezone="Africa/Douala")
    scheduler.add_job(
        daily_backup, "cron", hour=settings.backup_hour, args=[settings], id="daily_backup"
    )
    scheduler.start()
    return scheduler
