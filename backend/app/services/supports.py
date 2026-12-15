"""Supports de cours en PDF (SPEC F4), rattachés à l'EC de la séance.

Dépôt : l'enseignant de la séance (décision du 15/12 : un enseignant dépose pour un EC dès qu'il
y a une séance de cet EC à son nom). Lecture : les membres de la séance. Le fichier est vérifié
par sa signature, renommé au hasard et rangé hors du dossier servi publiquement.
"""

import secrets
from pathlib import Path

from sqlmodel import Session, col, func, select

from app.core.config import get_settings
from app.models import Seance, Support, Utilisateur
from app.services import deroulement
from app.services.audit import journaliser
from app.services.seances import ErreurSeance

TAILLE_MAX = 20 * 1024 * 1024  # décision du 15/12 : 20 Mo par PDF


def chemin(s: Support) -> Path:
    return get_settings().fichiers_dir / "supports" / Path(s.fichier).name


def deposer(
    session: Session, moi: Utilisateur, seance_id: int, titre: str, contenu: bytes
) -> Support:
    seance, role, _ = deroulement.salle(session, moi, seance_id)  # membre, sinon 404
    if role != "enseignant":
        raise ErreurSeance("hors_perimetre", "Seul l'enseignant du cours dépose des supports.")
    titre = titre.strip()
    if not titre:
        raise ErreurSeance("titre_vide", "Donnez un titre au support.")
    if len(contenu) > TAILLE_MAX:
        raise ErreurSeance("fichier_trop_gros", "Le PDF dépasse 20 Mo.")
    if not contenu.startswith(b"%PDF-"):
        raise ErreurSeance("fichier_invalide", "Déposez un fichier PDF.")
    precedente = session.exec(
        select(func.max(Support.version)).where(
            Support.ec_id == seance.ec_id, func.lower(Support.titre) == titre.lower()
        )
    ).one()
    s = Support(
        ec_id=seance.ec_id,
        titre=titre,
        fichier=secrets.token_hex(16) + ".pdf",
        taille=len(contenu),
        version=(precedente or 0) + 1,
        depose_par=moi.id,
    )
    chemin(s).parent.mkdir(parents=True, exist_ok=True)
    chemin(s).write_bytes(contenu)
    try:
        session.add(s)
        session.flush()
        journaliser(session, moi.id, "deposer", "support", s.id, apres={"ec": s.ec_id})
        session.commit()
    except Exception:
        chemin(s).unlink(missing_ok=True)  # pas de fichier orphelin si la base refuse
        raise
    session.refresh(s)
    return s


def lister(session: Session, moi: Utilisateur, seance_id: int) -> list[Support]:
    """Supports de l'EC de la séance, du plus récent au plus ancien."""
    seance, _, _ = deroulement.salle(session, moi, seance_id)
    return list(
        session.exec(
            select(Support)
            .where(Support.ec_id == seance.ec_id)
            .order_by(col(Support.depose_le).desc(), col(Support.id).desc())
        ).all()
    )


def un(session: Session, moi: Utilisateur, seance_id: int, support_id: int) -> Support:
    seance: Seance = deroulement.salle(session, moi, seance_id)[0]
    s = session.get(Support, support_id)
    if s is None or s.ec_id != seance.ec_id:
        raise ErreurSeance("support_introuvable", "Support introuvable.")
    return s
