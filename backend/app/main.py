import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import AccessLogMiddleware, setup_logging
from app.core.security_headers import SecurityHeadersMiddleware
from app.jobs.scheduler import start_scheduler
from app.routers import (
    auth,
    comptes,
    evaluations,
    grille,
    health,
    inscriptions,
    justificatifs,
    notifications,
    presences,
    responsables,
    resultats,
    seances,
)
from app.services.backup import acquire_db_lock
from app.ws import seance as ws_seance


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    # Verrou tenu tant que le backend tourne : empêche une restauration à chaud
    # et un second process (le planificateur ne doit tourner qu'une fois).
    lock = acquire_db_lock(settings.sqlite_path) if settings.est_sqlite else -1
    if lock is None:
        raise RuntimeError("un autre backend utilise déjà cette base")
    if settings.est_sqlite and settings.sqlite_path.exists():
        # Notes, matricules, hachés : lisibles par le seul compte du service, quel que soit
        # l'umask (SQLite donne ensuite ce mode aux fichiers -wal et -shm).
        os.chmod(settings.sqlite_path, 0o600)
    scheduler = None
    try:
        scheduler = start_scheduler(settings) if settings.scheduler_enabled else None
        yield
    finally:
        if scheduler:
            scheduler.shutdown(wait=False)
        if lock >= 0:
            os.close(lock)


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging()
    prod = settings.env == "prod"
    app = FastAPI(
        title="EduSmart ENSPD",
        version="0.1.0",
        lifespan=lifespan,
        # Documentation interactive désactivée en production (schéma OpenAPI exporté par script).
        docs_url=None if prod else "/docs",
        redoc_url=None,
        openapi_url=None if prod else "/openapi.json",
    )
    # Le dernier ajouté est le plus externe : en-têtes de sécurité > journal d'accès > CORS.
    if not prod:  # en prod, tout passe par nginx sur la même origine : pas de CORS
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[settings.frontend_origin],
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
        )
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(
        SecurityHeadersMiddleware, jitsi_domain=settings.jitsi_domain, swagger_ok=not prod
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(comptes.router)
    app.include_router(inscriptions.router)
    app.include_router(responsables.router)
    app.include_router(responsables.router_chefs)
    app.include_router(grille.router)
    app.include_router(seances.router)
    app.include_router(presences.router)
    app.include_router(justificatifs.router)
    app.include_router(evaluations.router)
    app.include_router(resultats.router)
    app.include_router(notifications.router)
    app.include_router(ws_seance.router)
    return app


app = create_app()
