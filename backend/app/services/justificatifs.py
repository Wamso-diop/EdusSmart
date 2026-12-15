"""Justificatifs d'absence (SPEC F5) : photo déposée par l'étudiant, traitée par la scolarité.

Le fichier est vérifié par sa signature (pas par son nom ni par le type annoncé), renommé au
hasard et rangé hors du dossier servi publiquement.
"""

import secrets
from pathlib import Path

from sqlmodel import Session, col, select

from app.core import horloge
from app.core.config import get_settings
from app.models import Justificatif, Presence, Utilisateur
from app.services.audit import journaliser

TAILLE_MAX = 5 * 1024 * 1024  # choix technique : une photo de téléphone compressée
SIGNATURES = {
    "image/jpeg": (b"\xff\xd8\xff", ".jpg"),
    "image/png": (b"\x89PNG\r\n\x1a\n", ".png"),
}


class ErreurJustificatif(Exception):
    def __init__(self, code: str, message: str):
        self.code, self.message = code, message


def type_image(contenu: bytes) -> tuple[str, str] | None:
    """(type MIME, extension) d'après les premiers octets, ou None si ce n'est pas une image."""
    if contenu[:4] == b"RIFF" and contenu[8:12] == b"WEBP":
        return "image/webp", ".webp"
    for mime, (signature, ext) in SIGNATURES.items():
        if contenu.startswith(signature):
            return mime, ext
    return None


def chemin(j: Justificatif) -> Path:
    return get_settings().fichiers_dir / Path(j.fichier).name


def deposer(
    session: Session, moi: Utilisateur, seance_id: int, contenu: bytes, motif: str | None
) -> Justificatif:
    if len(contenu) > TAILLE_MAX:
        raise ErreurJustificatif("fichier_trop_gros", "La photo dépasse 5 Mo.")
    genre = type_image(contenu)
    if genre is None:
        raise ErreurJustificatif("fichier_invalide", "Déposez une photo JPEG, PNG ou WebP.")
    presence = session.exec(
        select(Presence).where(Presence.seance_id == seance_id, Presence.etudiant_id == moi.id)
    ).first()
    if presence is None or presence.statut not in ("absent", "en_retard"):
        raise ErreurJustificatif(
            "rien_a_justifier", "Aucune absence ni aucun retard à justifier pour cette séance."
        )
    deja = session.exec(
        select(Justificatif).where(
            Justificatif.seance_id == seance_id,
            Justificatif.etudiant_id == moi.id,
            col(Justificatif.statut).in_(("en_attente", "accepte")),
        )
    ).first()
    if deja is not None:
        raise ErreurJustificatif(
            "conflit_justificatif", "Un justificatif est déjà déposé pour cette séance."
        )
    mime, ext = genre
    j = Justificatif(
        seance_id=seance_id,
        etudiant_id=moi.id,
        fichier=secrets.token_hex(16) + ext,
        type_mime=mime,
        motif=(motif or "").strip() or None,
    )
    dossier = get_settings().fichiers_dir
    dossier.mkdir(parents=True, exist_ok=True)
    chemin(j).write_bytes(contenu)
    try:
        session.add(j)
        session.flush()
        journaliser(session, moi.id, "deposer", "justificatif", j.id, apres={"seance": seance_id})
        session.commit()
    except Exception:
        chemin(j).unlink(missing_ok=True)  # pas de fichier orphelin si la base refuse
        raise
    session.refresh(j)
    return j


def decider(
    session: Session, acteur: Utilisateur, j_id: int, accepte: bool, commentaire: str | None
) -> Justificatif:
    j = session.get(Justificatif, j_id)
    if j is None:
        raise ErreurJustificatif("justificatif_introuvable", "Justificatif introuvable.")
    if j.statut != "en_attente":
        raise ErreurJustificatif("conflit_deja_traite", "Ce justificatif a déjà été traité.")
    j.statut = "accepte" if accepte else "refuse"
    j.traite_par, j.traite_le = acteur.id, horloge.maintenant()
    j.commentaire = (commentaire or "").strip() or None
    apres: dict = {"statut": j.statut}
    if accepte:
        p = session.exec(
            select(Presence).where(
                Presence.seance_id == j.seance_id, Presence.etudiant_id == j.etudiant_id
            )
        ).one()
        apres["presence"] = {"avant": p.statut, "apres": "justifie"}
        p.statut, p.source, p.valide_par = "justifie", "justificatif", acteur.id
        session.add(p)
    session.add(j)
    journaliser(session, acteur.id, "decider", "justificatif", j.id, apres=apres)
    session.commit()
    session.refresh(j)
    return j
