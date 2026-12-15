import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration lue depuis l'environnement et le fichier .env (jamais commité)."""

    # Le .env racine sert en dev (backend lancé depuis backend/) ; un backend/.env le surcharge.
    # Aucun fichier lu ici : les secrets du .env sont chiffrés par dotenvx, qui les déchiffre et les
    # passe en variables d'environnement (« dotenvx run -f ../.env -- … »). Lire le .env directement
    # donnerait des valeurs « encrypted:… » sans erreur visible.
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    # Sûr par défaut : un serveur où ENV a été oublié se comporte en production (pas de /docs,
    # pas de comptes de démonstration, JWT_SECRET exigé). Le .env de développement met ENV=dev.
    env: Literal["dev", "test", "prod"] = "prod"
    database_url: str = "sqlite:///./data/edusmart.db"
    frontend_origin: str = "http://localhost:5173"
    jwt_secret: str = ""
    jitsi_domain: str = "meet.jit.si"
    # Année académique en cours (décision de Boris, 14/12/2026) : à changer à chaque rentrée.
    annee_academique: str = Field("2026-2027", pattern=r"^\d{4}-\d{4}$")
    # Alerte au-delà de N absences non justifiées par EC (décision du 15/12/2026 : N = 3).
    seuil_absences: int = Field(3, ge=1, le=50)

    backup_dir: Path = Path("./backups")
    # Justificatifs déposés : hors du dossier servi par nginx, lus seulement via l'API.
    fichiers_dir: Path = Path("./data/justificatifs")
    backup_keep: int = Field(14, ge=1)
    backup_hour: int = Field(2, ge=0, le=23)  # heure de Douala
    scheduler_enabled: bool = True

    # Authentification (choix de sécurité, pas des règles de l'école)
    acces_min: int = Field(15, ge=1, le=60)  # durée du JWT d'accès
    refresh_jours: int = Field(30, ge=1, le=90)
    # Verrouillage : 5 échecs depuis un même appareil (IP + identifiant) le bloquent ; le compte
    # lui-même n'est bloqué qu'après 20 échecs, d'où qu'ils viennent (pas de blocage d'une classe
    # entière par un tiers qui connaît les matricules).
    echecs_appareil_max: int = Field(5, ge=3, le=20)
    echecs_max: int = Field(20, ge=5, le=100)
    verrou_min: int = Field(15, ge=1, le=1440)
    # Échecs par adresse IP et par fenêtre de 5 min. Élevé : le campus et les opérateurs mobiles
    # (CGNAT) font sortir beaucoup d'étudiants sous la même adresse ; le verrou par compte protège.
    ip_tentatives_max: int = Field(100, ge=5)
    # Chemin vu par le navigateur : /api est retiré par le relais (nginx, proxy Vite).
    refresh_cookie_path: str = "/api/auth"

    gemini_api_key: str = ""
    mistral_api_key: str = ""
    groq_api_key: str = ""

    @model_validator(mode="after")
    def _check(self) -> "Settings":
        if self.env == "prod" and len(self.jwt_secret) < 32:
            raise ValueError("JWT_SECRET (>= 32 caractères) est obligatoire en production")
        if not self.jwt_secret:
            # Hors prod : secret aléatoire par démarrage, jamais une clé vide.
            self.jwt_secret = secrets.token_urlsafe(48)
        # Supabase et Render donnent « postgres(ql)://… » : SQLAlchemy veut le pilote explicite.
        for prefixe in ("postgres://", "postgresql://"):
            if self.database_url.startswith(prefixe):
                reste = self.database_url.removeprefix(prefixe)
                self.database_url = "postgresql+psycopg://" + reste
        if "*" in self.frontend_origin:
            raise ValueError("FRONTEND_ORIGIN ne peut pas être '*' (CORS avec cookies)")
        return self

    @property
    def est_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def sqlite_path(self) -> Path:
        return Path(self.database_url.removeprefix("sqlite:///"))


@lru_cache
def get_settings() -> Settings:
    return Settings()
