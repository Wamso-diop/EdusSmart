import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

from app.services.backup import BackupError, create_backup, list_backups, restore_backup


def make_db(path: Path, rows: int) -> None:
    con = sqlite3.connect(path)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE IF NOT EXISTS t (id INTEGER PRIMARY KEY, v TEXT)")
    con.executemany("INSERT INTO t (v) VALUES (?)", [(f"ligne {i} é à ç",) for i in range(rows)])
    con.commit()
    con.close()


def rows(path: Path) -> list:
    con = sqlite3.connect(path)
    try:
        return con.execute("SELECT * FROM t ORDER BY id").fetchall()
    finally:
        con.close()


def test_backup_then_restore_after_loss(tmp_path):
    db, bdir = tmp_path / "data" / "edusmart.db", tmp_path / "backups"
    db.parent.mkdir()
    make_db(db, 100)
    expected = rows(db)

    b = create_backup(db, bdir, keep=5)
    assert b.exists() and b.suffix == ".db"
    assert [p.name for p in bdir.iterdir()] == [b.name]  # aucun -wal/-shm orphelin

    db.unlink()  # perte de la base
    for s in ("-wal", "-shm"):
        Path(f"{db}{s}").unlink(missing_ok=True)
    assert restore_backup(b, db) is None
    assert rows(db) == expected


def test_restore_keeps_previous_db_and_wal_aside(tmp_path):
    db, bdir = tmp_path / "edusmart.db", tmp_path / "b"
    make_db(db, 10)
    b = create_backup(db, bdir, keep=5)
    con = sqlite3.connect(db)  # écrit après la sauvegarde, connexion laissée ouverte => WAL présent
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("INSERT INTO t (v) VALUES ('après')")
    con.commit()
    aside = restore_backup(b, db)
    con.close()
    assert aside is not None and aside.exists()
    assert len(rows(db)) == 10
    assert not Path(f"{db}-wal").exists() or Path(f"{db}-wal").stat().st_size == 0


def test_backup_includes_uncheckpointed_wal_data(tmp_path):
    db = tmp_path / "edusmart.db"
    make_db(db, 1)
    con = sqlite3.connect(db)
    con.execute("PRAGMA wal_autocheckpoint=0")
    con.execute("INSERT INTO t (v) VALUES ('dans le wal')")
    con.commit()
    b = create_backup(db, tmp_path / "b", keep=2)
    con.close()
    assert len(rows(b)) == 2


def test_rotation_keeps_most_recent(tmp_path):
    db, bdir = tmp_path / "edusmart.db", tmp_path / "b"
    make_db(db, 1)
    made = []
    for _ in range(5):
        made.append(create_backup(db, bdir, keep=3))
        time.sleep(0.001)
    assert list_backups(bdir) == made[-3:]


def test_errors(tmp_path):
    with pytest.raises(BackupError):
        create_backup(tmp_path / "absente.db", tmp_path / "b", keep=1)
    with pytest.raises(ValueError):
        create_backup(tmp_path / "x.db", tmp_path / "b", keep=0)
    bad = tmp_path / "edusmart-corrompue.db"
    bad.write_bytes(b"pas une base sqlite" * 100)
    with pytest.raises(BackupError):
        restore_backup(bad, tmp_path / "edusmart.db")
    with pytest.raises(BackupError):
        restore_backup(tmp_path / "absente.db", tmp_path / "edusmart.db")
    assert list_backups(tmp_path / "nexiste-pas") == []


def test_scheduler_job(settings, caplog):
    from app.core import db as appdb
    from app.jobs.scheduler import daily_backup, start_scheduler

    daily_backup(settings)  # pas de base : erreur journalisée, pas d'exception
    assert "sauvegarde en échec" in caplog.text
    with appdb.engine.connect():
        pass
    daily_backup(settings)
    assert len(list_backups(settings.backup_dir)) == 1
    sch = start_scheduler(settings)
    try:
        job = sch.get_job("daily_backup")
        assert job is not None and "hour='2'" in str(job.trigger)
    finally:
        sch.shutdown(wait=False)


def test_restore_script_cli(settings, tmp_path):
    from app.core import db as appdb

    with appdb.engine.connect():
        pass
    make_db(settings.sqlite_path, 3)
    b = create_backup(settings.sqlite_path, settings.backup_dir, keep=2)
    appdb.engine.dispose()
    settings.sqlite_path.unlink()
    root = Path(__file__).resolve().parents[1]
    env = {"ENV": "test", "DATABASE_URL": settings.database_url, "PATH": "/usr/bin:/bin"}
    out = subprocess.run(
        [sys.executable, str(root / "scripts/restore.py"), str(b)],
        env=env,
        capture_output=True,
        text=True,
        cwd=tmp_path,
        check=True,
    )
    assert "Restauration ok" in out.stdout
    assert len(rows(settings.sqlite_path)) == 3


def test_files_are_private(tmp_path):
    db = tmp_path / "edusmart.db"
    make_db(db, 1)
    b = create_backup(db, tmp_path / "b", keep=2)
    assert b.stat().st_mode & 0o777 == 0o600
    restore_backup(b, db)
    assert db.stat().st_mode & 0o777 == 0o600


def test_failed_copy_leaves_no_tmp(tmp_path, monkeypatch):
    db, bdir = tmp_path / "edusmart.db", tmp_path / "b"
    make_db(db, 1)

    class Boom(sqlite3.Connection):
        def backup(self, *a, **k):
            raise sqlite3.OperationalError("disque plein")

    real = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda p, *a, **k: real(p, factory=Boom))
    with pytest.raises(sqlite3.OperationalError):
        create_backup(db, bdir, keep=2)
    assert list(bdir.iterdir()) == []


def test_restore_refused_while_backend_holds_lock(tmp_path):
    import os

    from app.services.backup import acquire_db_lock

    db = tmp_path / "edusmart.db"
    make_db(db, 2)
    b = create_backup(db, tmp_path / "b", keep=2)
    fd = acquire_db_lock(db)
    assert fd is not None and acquire_db_lock(db) is None
    try:
        with pytest.raises(BackupError, match="arrêter"):
            restore_backup(b, db)
        assert len(rows(db)) == 2  # base intacte
    finally:
        os.close(fd)
    restore_backup(b, db)


def test_two_restores_same_second_keep_both_copies(tmp_path):
    db = tmp_path / "edusmart.db"
    make_db(db, 1)
    b = create_backup(db, tmp_path / "b", keep=2)
    a1 = restore_backup(b, db)
    a2 = restore_backup(b, db)
    assert a1 != a2 and a1.exists() and a2.exists()
