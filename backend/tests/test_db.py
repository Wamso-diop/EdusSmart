from sqlalchemy import text

from app.core import db


def test_sqlite_pragmas(settings):
    with db.engine.connect() as con:
        assert con.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert con.execute(text("PRAGMA foreign_keys")).scalar() == 1
        assert con.execute(text("PRAGMA busy_timeout")).scalar() == 5000


def test_get_session(settings):
    session = next(db.get_session())
    assert session.exec(text("SELECT 1")).scalar() == 1


def test_migrations_up_down_up(settings):
    from alembic import command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    cfg.attributes["url"] = settings.database_url
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    with db.engine.connect() as con:
        assert con.execute(text("SELECT version_num FROM alembic_version")).scalar() == "0010"


def test_migration_matches_models(settings):
    """La migration écrite à la main crée exactement le schéma des modèles."""
    from alembic import command
    from alembic.autogenerate import compare_metadata
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from sqlmodel import SQLModel

    import app.models  # noqa: F401

    cfg = Config("alembic.ini")
    cfg.attributes["url"] = settings.database_url
    command.upgrade(cfg, "head")
    with db.engine.connect() as con:
        ecarts = compare_metadata(MigrationContext.configure(con), SQLModel.metadata)
        roles = con.execute(text("SELECT code FROM role ORDER BY id")).scalars().all()
    assert ecarts == []
    assert roles == list(app.models.ROLES)


def test_sql_parameters_never_logged(settings):
    import pytest
    from sqlalchemy.exc import IntegrityError

    with db.engine.begin() as con:
        con.execute(text("CREATE TABLE u (matricule TEXT UNIQUE)"))
        con.execute(text("INSERT INTO u VALUES ('19G00001')"))
    with pytest.raises(IntegrityError) as e, db.engine.begin() as con:
        con.execute(text("INSERT INTO u VALUES (:m)"), {"m": "19G00001"})
    assert "19G00001" not in str(e.value)


def test_backend_makes_db_private_at_startup(settings):
    import os

    from fastapi.testclient import TestClient

    from app.main import create_app

    with db.engine.connect():
        pass
    os.chmod(settings.sqlite_path, 0o644)
    with TestClient(create_app()):
        assert settings.sqlite_path.stat().st_mode & 0o777 == 0o600


def test_migrations_gardent_les_donnees(settings):
    """Les migrations qui recréent une table (SQLite batch) ne doivent rien effacer en cascade."""
    from alembic import command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    cfg.attributes["url"] = settings.database_url
    command.upgrade(cfg, "0002")
    with db.engine.begin() as con:
        con.execute(
            text(
                "INSERT INTO utilisateur (id, matricule, nom, prenom, mot_de_passe_hash,"
                " doit_changer_mdp, actif, echecs_connexion, cree_le)"
                " VALUES (1, 'X1', 'N', 'P', 'h', 0, 1, 0, '2026-12-14')"
            )
        )
        con.execute(text("INSERT INTO utilisateur_role VALUES (1, 1)"))
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0002")
    command.upgrade(cfg, "head")
    with db.engine.connect() as con:
        assert con.execute(text("SELECT count(*) FROM utilisateur_role")).scalar() == 1
        assert con.execute(text("PRAGMA foreign_keys")).scalar() == 1
