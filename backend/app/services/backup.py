"""Sauvegarde et restauration de la base SQLite (API .backup de la stdlib, sûre en mode WAL)."""

import fcntl
import os
import shutil
import sqlite3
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

    try:
        src = sqlite3.connect(db_path)
        dst = sqlite3.connect(tmp)
        try:
            src.backup(dst)
            # La copie hérite du mode WAL : on la repasse en fichier unique, sinon des
            # .tmp-wal/.tmp-shm orphelins restent à côté de chaque sauvegarde.
            dst.execute("PRAGMA journal_mode=DELETE")
        finally:
            dst.close()
            src.close()
    except BaseException:
        tmp.unlink(missing_ok=True)  # pas de .tmp orphelin sur un disque déjà plein
        raise
    os.chmod(tmp, 0o600)  # notes, matricules, hachés : lisibles par le seul compte du service
    if not _integrity_ok(tmp):
        tmp.unlink(missing_ok=True)
        raise BackupError("la sauvegarde ne passe pas integrity_check")
    tmp.rename(target)  # un fichier .db visible est toujours complet

    for old in list_backups(backup_dir)[:-keep]:
        old.unlink()
    return target


def restore_backup(backup: Path, db_path: Path) -> Path | None:
    """Remplace la base par la sauvegarde. L'ancienne base est mise de côté (jamais supprimée).

    Refusée si le backend tourne (verrou tenu). Retourne le chemin de la copie de l'ancienne base.
    """
    if not backup.is_file() or not _integrity_ok(backup):
        raise BackupError(f"sauvegarde absente ou corrompue : {backup}")
    lock = acquire_db_lock(db_path)
    if lock is None:
        raise BackupError("le backend utilise la base : l'arrêter avant de restaurer")
    try:
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
        aside = db_path.with_name(f"{db_path.name}.avant-restauration-{stamp}")
        moved = False
        # Base et journaux WAL déplacés ensemble : rien n'est supprimé, rien n'est rejoué.
        for suffix in ("", "-wal", "-shm"):
            current = db_path.with_name(db_path.name + suffix)
            if current.exists():
                shutil.move(current, aside.with_name(aside.name + suffix))
                moved = True
        shutil.copy2(backup, db_path)
        os.chmod(db_path, 0o600)
    finally:
        os.close(lock)
    return aside if moved else None


def acquire_db_lock(db_path: Path) -> int | None:
    """Verrou exclusif tenu par le backend toute sa vie. None si un autre process le tient."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(db_path.with_name(db_path.name + ".lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd
