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
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://front.test")
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    for k in ("GEMINI_API_KEY", "MISTRAL_API_KEY", "GROQ_API_KEY"):
        monkeypatch.setenv(k, "")
    config.get_settings.cache_clear()
    s = config.get_settings()
    monkeypatch.setattr(db, "engine", db.make_engine(s.database_url))
    yield s
    db.engine.dispose()
    config.get_settings.cache_clear()


@pytest.fixture
def client(settings):
    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c
