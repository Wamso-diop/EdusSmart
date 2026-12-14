"""Lecture sûre d'un classeur Excel déposé (imports de comptes et de grille).

Un .xlsx est un zip : taille déposée, taille décompressée (bombe zip), colonnes et lignes bornées.
"""

import io
import unicodedata
import zipfile
from collections.abc import Iterator

from openpyxl import load_workbook

TAILLE_MAX = 2 * 1024 * 1024  # 2 Mo
DECOMPRESSE_MAX = 40 * 1024 * 1024
LIGNES_PARCOURUES_MAX = 20_000
DEBUTS_INTERDITS = ("=", "+", "-", "@")  # formules Excel


class FichierInvalide(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def norme(texte: object) -> str:
    """Minuscules sans accents, pour reconnaître un en-tête ou un nom."""
    t = unicodedata.normalize("NFKD", str(texte).strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def texte(valeur: object) -> str:
    if valeur is None:
        return ""
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)  # code ou matricule saisi comme nombre dans Excel
    return " ".join(str(valeur).split())


def lignes(contenu: bytes) -> Iterator[tuple[int, tuple]]:
    """(numéro de ligne Excel, valeurs) de la première feuille, en-tête compris (ligne 1)."""
    if len(contenu) > TAILLE_MAX:
        raise FichierInvalide("Le fichier dépasse 2 Mo.")
    if not contenu.startswith(b"PK\x03\x04"):
        raise FichierInvalide("Le fichier doit être un classeur Excel (.xlsx).")
    try:
        with zipfile.ZipFile(io.BytesIO(contenu)) as archive:
            decompresse = sum(info.file_size for info in archive.infolist())
    except zipfile.BadZipFile:
        raise FichierInvalide("Le classeur Excel est illisible.") from None
    if decompresse > DECOMPRESSE_MAX:
        raise FichierInvalide("Le classeur est trop volumineux une fois décompressé.")
    try:
        classeur = load_workbook(io.BytesIO(contenu), read_only=True, data_only=True)
    except Exception:
        raise FichierInvalide("Le classeur Excel est illisible.") from None
    for numero, valeurs in enumerate(
        classeur.worksheets[0].iter_rows(values_only=True, max_col=50), start=1
    ):
        if numero > LIGNES_PARCOURUES_MAX:
            raise FichierInvalide(f"Au plus {LIGNES_PARCOURUES_MAX} lignes dans la feuille.")
        yield numero, valeurs
