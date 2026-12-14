"""Règle des mots de passe (décision de Boris, 14/12/2026).

10 caractères minimum, sans obligation de majuscule ni de symbole ; refus des mots de passe
courants, du matricule et de l'e-mail.
"""

import secrets
import unicodedata
from functools import lru_cache
from pathlib import Path

LONGUEUR_MIN = 10
LONGUEUR_MAX = 128  # borne le coût du hachage argon2
_SUITES = (
    "0123456789",
    "abcdefghijklmnopqrstuvwxyz",
    "azertyuiop",
    "qwertyuiop",
    "qsdfghjklm",
    "asdfghjkl",
    "wxcvbn",
    "zxcvbnm",
)
# Sans caractères ambigus (0/O, 1/l/I) : le mot de passe provisoire est recopié à la main.
_ALPHABET_PROVISOIRE = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


@lru_cache
def _courants() -> frozenset[str]:
    fichier = Path(__file__).with_name("mots_de_passe_courants.txt")
    return frozenset(
        ligne.strip().lower()
        for ligne in fichier.read_text().splitlines()
        if ligne.strip() and not ligne.startswith("#")
    )


def _sans_accents(texte: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texte.lower()) if not unicodedata.combining(c)
    )


def _est_suite(mdp: str) -> bool:
    """Un seul caractère répété, ou un morceau d'une suite (dans un sens ou dans l'autre)."""
    if len(set(mdp)) <= 2:
        return True
    for suite in _SUITES:
        for s in (suite, suite[::-1]):
            if mdp in s * 3:  # *3 : « 7890123456 » boucle sur la suite des chiffres
                return True
    return False


def erreurs_mot_de_passe(
    mdp: str, matricule: str | None = None, email: str | None = None
) -> list[str]:
    """Liste des règles non respectées (vide si le mot de passe est accepté)."""
    if len(mdp) < LONGUEUR_MIN:
        return [f"Au moins {LONGUEUR_MIN} caractères."]
    if len(mdp) > LONGUEUR_MAX:
        return [f"Au plus {LONGUEUR_MAX} caractères."]
    erreurs = []
    simple = _sans_accents(mdp)
    if simple in _courants() or _est_suite(simple):
        erreurs.append("Ce mot de passe est trop courant ou trop facile à deviner.")
    if matricule and matricule.lower() in simple:
        erreurs.append("Le mot de passe ne doit pas contenir votre matricule.")
    if email:
        local = email.lower().split("@")[0]
        if len(local) >= 4 and local in simple:
            erreurs.append("Le mot de passe ne doit pas contenir votre adresse e-mail.")
    return erreurs


def mot_de_passe_provisoire() -> str:
    """10 caractères tirés au hasard (secrets), qui respectent la règle."""
    while True:
        mdp = "".join(secrets.choice(_ALPHABET_PROVISOIRE) for _ in range(LONGUEUR_MIN))
        if not erreurs_mot_de_passe(mdp):
            return mdp
