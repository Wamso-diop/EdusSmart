from app.core import db


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_ready_fresh_install_is_degraded_not_failed(client):
    r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["base"] is True
    assert body["status"] == "degrade"
    assert body["derniere_sauvegarde_h"] is None
    assert body["ia_configuree"] is False


def test_ready_ok_with_backup_and_ai_key(client, settings, monkeypatch):
    from app.core import config
    from app.services.backup import create_backup

    with db.engine.connect():
        pass  # crée le fichier de base
    create_backup(settings.sqlite_path, settings.backup_dir, 3)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    config.get_settings.cache_clear()
    body = client.get("/ready").json()
    assert body["status"] == "ok", body
    assert body["derniere_sauvegarde_h"] == 0.0


def test_ready_old_backup_warns(client, settings):
    import os

    from app.services.backup import create_backup

    with db.engine.connect():
        pass
    b = create_backup(settings.sqlite_path, settings.backup_dir, 3)
    old = b.stat().st_mtime - 27 * 3600
    os.utime(b, (old, old))
    body = client.get("/ready").json()
    assert "dernière sauvegarde de plus de 26 h" in body["avertissements"]


def test_ready_db_down_returns_503(client, monkeypatch):
    class Broken:
        def connect(self):
            raise RuntimeError("base injoignable")

        def dispose(self):
            pass

    monkeypatch.setattr(db, "engine", Broken())
    r = client.get("/ready")
    assert r.status_code == 503
    assert r.json()["status"] == "ko"


def test_ready_backup_dir_not_creatable_is_degraded(client, settings, monkeypatch):
    from pathlib import Path

    def refuse(*a, **k):
        raise PermissionError("lecture seule")

    monkeypatch.setattr(Path, "mkdir", refuse)
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["sauvegardes_ecriture"] is False


def test_second_backend_on_same_db_refuses_to_start(client):
    import pytest
    from fastapi.testclient import TestClient

    from app.main import create_app

    with pytest.raises(RuntimeError, match="autre backend"), TestClient(create_app()):
        pass
