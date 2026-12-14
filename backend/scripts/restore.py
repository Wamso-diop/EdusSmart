"""Restaure une sauvegarde. Usage : python scripts/restore.py backups/edusmart-XXXX.db

Arrêter le backend avant (la restauration est refusée sinon), le relancer après.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.services.backup import BackupError, restore_backup  # noqa: E402

if len(sys.argv) != 2:
    sys.exit(__doc__)
try:
    aside = restore_backup(Path(sys.argv[1]), get_settings().sqlite_path)
except BackupError as e:
    sys.exit(f"Échec : {e}")
print("Restauration ok." + (f" Ancienne base conservée : {aside}" if aside else ""))
