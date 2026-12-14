from sqlalchemy import Engine, event
from sqlmodel import Session, create_engine

from app.core.config import get_settings


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite:///"):
        from pathlib import Path

        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    # hide_parameters : les valeurs SQL (matricules, notes) ne finissent jamais dans les logs.
    engine = create_engine(url, connect_args={"check_same_thread": False}, hide_parameters=True)

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi_conn, _record):  # exécuté à chaque nouvelle connexion
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=5000")
        cur.close()

    return engine


engine = make_engine(get_settings().database_url)


def get_session():
    with Session(engine) as session:
        yield session
