from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import AccessLogMiddleware, setup_logging
from app.core.security_headers import SecurityHeadersMiddleware
from app.jobs.scheduler import start_scheduler
from app.routers import health


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    scheduler = start_scheduler(settings) if settings.scheduler_enabled else None
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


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
    app.add_middleware(SecurityHeadersMiddleware, jitsi_domain=settings.jitsi_domain)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.add_middleware(AccessLogMiddleware)
    app.include_router(health.router)
    return app


app = create_app()
