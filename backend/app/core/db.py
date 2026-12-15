from sqlalchemy import Engine, event
from sqlmodel import Session, create_engine

from app.core.config import get_settings


def make_engine(url: str) -> Engine:
    # hide_parameters : les valeurs SQL (matricules, notes) ne finissent jamais dans les logs.
    if not url.startswith("sqlite"):
        # Postgres (démo hébergée sur Supabase) : pool_pre_ping écarte les connexions coupées
        # par le pooler pendant que le backend dort.
        engine = create_engine(url, hide_parameters=True, pool_pre_ping=True)

        @event.listens_for(engine, "connect")
        def _utc(dbapi_conn, _record):
            # Colonnes sans fuseau : les dates y sont en UTC (règle 9). Sans ce réglage, Postgres
            # convertit vers le fuseau du serveur à l'écriture et décale tout d'une heure ou plus.
            cur = dbapi_conn.cursor()
            cur.execute("SET TIME ZONE 'UTC'")
            cur.close()
            dbapi_conn.commit()

        return engine
    if url.startswith("sqlite:///"):
        from pathlib import Path

        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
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
