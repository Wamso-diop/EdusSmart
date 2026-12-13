"""Sauvegarde et restauration de la base SQLite (API .backup de la stdlib, sûre en mode WAL)."""

import shutil
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path

PREFIX = "edusmart-"


class BackupError(RuntimeError):
    pass


def _integrity_ok(path: Path) -> bool:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    except sqlite3.DatabaseError:
        return False
    finally:
        con.close()


def list_backups(backup_dir: Path) -> list[Path]:
    """Sauvegardes du plus ancien au plus récent (le nom contient l'horodatage UTC)."""
    if not backup_dir.is_dir():
        return []
    return sorted(backup_dir.glob(f"{PREFIX}*.db"))


def create_backup(db_path: Path, backup_dir: Path, keep: int) -> Path:
    """Copie cohérente de la base, vérifiée, puis rotation : on garde les `keep` plus récentes."""
    if keep < 1:
        raise ValueError("keep doit être >= 1")
    if not db_path.is_file():
        raise BackupError(f"base introuvable : {db_path}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    target = backup_dir / f"{PREFIX}{stamp}.db"
    tmp = target.with_suffix(".tmp")

    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(tmp)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    if not _integrity_ok(tmp):
        tmp.unlink(missing_ok=True)
        raise BackupError("la sauvegarde ne passe pas integrity_check")
    tmp.rename(target)  # un fichier .db visible est toujours complet

    for old in list_backups(backup_dir)[:-keep]:
        old.unlink()
    return target


def restore_backup(backup: Path, db_path: Path) -> Path | None:
    """Remplace la base par la sauvegarde. L'ancienne base est mise de côté (jamais supprimée).

    À lancer application arrêtée. Retourne le chemin de la copie de l'ancienne base.
    """
    if not backup.is_file() or not _integrity_ok(backup):
        raise BackupError(f"sauvegarde absente ou corrompue : {backup}")
    aside = db_path.with_name(f"{db_path.name}.avant-restauration-{int(time.time())}")
    moved = False
    # La base et ses journaux WAL sont déplacés ensemble : rien n'est supprimé, rien n'est rejoué.
    for suffix in ("", "-wal", "-shm"):
        current = db_path.with_name(db_path.name + suffix)
        if current.exists():
            shutil.move(current, aside.with_name(aside.name + suffix))
            moved = True
    db_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(backup, db_path)
    return aside if moved else None
