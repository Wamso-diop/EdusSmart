import os

# Les tests ne passent pas par dotenvx : sans ENV, la configuration se mettrait en production
# (sûre par défaut) et exigerait un JWT_SECRET dès l'import des modules.
os.environ.setdefault("ENV", "test")

import pytest
from fastapi.testclient import TestClient

from app.core import config, db


@pytest.fixture
def settings(tmp_path, monkeypatch):
    # Les tests ne lisent jamais le .env du développeur.
    monkeypatch.setitem(config.Settings.model_config, "env_file", None)
    monkeypatch.setenv("ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "backups"))
    monkeypatch.setenv("FICHIERS_DIR", str(tmp_path / "justificatifs"))
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://front.test")
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    monkeypatch.setenv("REFRESH_COOKIE_PATH", "/auth")  # pas de relais /api dans les tests
    for k in ("GEMINI_API_KEY", "MISTRAL_API_KEY", "GROQ_API_KEY"):
        monkeypatch.setenv(k, "")
    config.get_settings.cache_clear()
    s = config.get_settings()
    monkeypatch.setattr(db, "engine", db.make_engine(s.database_url))
    yield s
    db.engine.dispose()
    config.get_settings.cache_clear()


@pytest.fixture
def base(settings, monkeypatch):
    """Base de test migrée (alembic upgrade head : la migration est testée à chaque fois)."""
    from alembic import command
    from alembic.config import Config

    from app.routers import auth

    monkeypatch.setattr(auth, "_limiteur", None)
    from app.services import auth as service_auth

    monkeypatch.setattr(service_auth, "_par_appareil", None)
    cfg = Config("alembic.ini")
    cfg.attributes["url"] = settings.database_url
    command.upgrade(cfg, "head")


@pytest.fixture
def client(base):
    from app.main import create_app

    # https : le cookie de session est « Secure », il n'est pas renvoyé en http.
    with TestClient(create_app(), base_url="https://testserver") as c:
        yield c


MDP = "cheval-agrafe-pile-42"


@pytest.fixture
def compte(base):
    """Fabrique de comptes : compte(["etudiant"], matricule="19G001", provisoire=True)."""
    from sqlmodel import Session, select

    from app.core import security
    from app.models import Role, Utilisateur

    hache = security.hacher(MDP)
    n = iter(range(1, 1000))

    def fabriquer(roles=("etudiant",), matricule=None, email=None, provisoire=False, **champs):
        i = next(n)
        with Session(db.engine) as session:
            tous = {r.code: r for r in session.exec(select(Role)).all()}
            u = Utilisateur(
                matricule=matricule or f"T{i:04d}",
                email=email,
                nom=champs.pop("nom", f"Nom{i}"),
                prenom=champs.pop("prenom", "Test"),
                mot_de_passe_hash=hache,
                doit_changer_mdp=provisoire,
                roles=[tous[r] for r in roles],
                **champs,
            )
            session.add(u)
            session.commit()
            session.refresh(u)
            return u

    return fabriquer


@pytest.fixture
def connecter(client):
    """Ouvre une session et renvoie les en-têtes Authorization."""

    def faire(identifiant, mdp=MDP):
        r = client.post("/auth/connexion", json={"identifiant": identifiant, "mot_de_passe": mdp})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['jeton_acces']}"}

    return faire
