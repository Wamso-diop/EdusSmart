from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration lue depuis l'environnement et le fichier .env (jamais commité)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "dev"  # dev | test | prod
    database_url: str = "sqlite:///./data/edusmart.db"
    frontend_origin: str = "http://localhost:5173"
    jwt_secret: str = ""
    jitsi_domain: str = "8x8.vc"

    backup_dir: Path = Path("./backups")
    backup_keep: int = 14
    backup_hour: int = 2  # heure de Douala
    scheduler_enabled: bool = True

    gemini_api_key: str = ""
    mistral_api_key: str = ""
    groq_api_key: str = ""

    @model_validator(mode="after")
    def _secret_required_outside_dev(self) -> "Settings":
        if self.env == "prod" and len(self.jwt_secret) < 32:
            raise ValueError("JWT_SECRET (>= 32 caractères) est obligatoire en production")
        return self

    @property
    def sqlite_path(self) -> Path:
        return Path(self.database_url.removeprefix("sqlite:///"))


@lru_cache
def get_settings() -> Settings:
    return Settings()
