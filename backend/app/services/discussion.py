"""Discussion de la salle de cours (SPEC F4) : l'enseignant et la classe de la séance écrivent
pendant le cours, et relisent après."""

from sqlmodel import Session, col, select

from app.models import MessageSalle, Utilisateur
from app.services import deroulement
from app.services.seances import ErreurSeance

LOT = 200  # messages renvoyés au plus par lecture


def ecrire(session: Session, moi: Utilisateur, seance_id: int, texte: str) -> MessageSalle:
    seance, _, _ = deroulement.salle(session, moi, seance_id)  # membre de la séance, sinon 404
    if seance.statut != "en_cours":
        raise ErreurSeance("discussion_fermee", "La discussion est ouverte pendant le cours.")
    texte = texte.strip()
    if not texte:
        raise ErreurSeance("message_vide", "Écrivez un message.")
    m = MessageSalle(seance_id=seance_id, auteur_id=moi.id, texte=texte)
    session.add(m)
    session.commit()
    session.refresh(m)
    return m


def lire(
    session: Session, moi: Utilisateur, seance_id: int, apres: int
) -> tuple[int, list[tuple[MessageSalle, Utilisateur]]]:
    """Id de l'enseignant et messages d'id > apres, dans l'ordre (lecture par morceaux)."""
    seance, _, _ = deroulement.salle(session, moi, seance_id)
    lignes = session.exec(
        select(MessageSalle, Utilisateur)
        .join(Utilisateur, col(Utilisateur.id) == MessageSalle.auteur_id)
        .where(MessageSalle.seance_id == seance_id, col(MessageSalle.id) > apres)
        .order_by(col(MessageSalle.id))
        .limit(LOT)
    ).all()
    return seance.enseignant_id, list(lignes)
