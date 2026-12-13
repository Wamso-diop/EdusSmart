"""Sauvegarde immédiate (en plus de la tâche quotidienne)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.services.backup import create_backup  # noqa: E402

s = get_settings()
print(create_backup(s.sqlite_path, s.backup_dir, s.backup_keep))
