from logging.config import fileConfig

from alembic import context
from sqlmodel import SQLModel

import app.models  # noqa: F401  (enregistre les tables dans SQLModel.metadata)
from app.core.config import get_settings
from app.core.db import make_engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

target_metadata = SQLModel.metadata


def run_migrations_online() -> None:
    url = context.config.attributes.get("url") or get_settings().database_url
    engine = make_engine(url)
    with engine.connect() as connection:
        # SQLite recrée une table pour la modifier (batch) : avec les clés étrangères actives et
        # ON DELETE CASCADE, supprimer l'ancienne table effacerait les lignes liées (rôles,
        # sessions…). Désactivées le temps de la migration (doc SQLite, « ALTER TABLE »).
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()  # le PRAGMA a ouvert une transaction implicite : on la ferme
        # render_as_batch : SQLite ne sait pas modifier une colonne sans recréer la table.
        context.configure(
            connection=connection, target_metadata=target_metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
        if connection.dialect.name == "sqlite":
            # Vérifie qu'aucune ligne ne pointe vers une ligne absente, puis réactive.
            orphelins = connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
            if orphelins:
                raise RuntimeError(f"migration : références cassées {orphelins[:5]}")
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()
    engine.dispose()


run_migrations_online()
