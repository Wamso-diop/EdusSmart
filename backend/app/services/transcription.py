"""Transcription de la séance (SPEC F6) : l'enseignant dicte via la Web Speech API de son
navigateur, qui envoie des segments de texte. Le serveur les horodate lui-même."""

from sqlmodel import Session, col, select

from app.core import horloge
from app.models import TranscriptSegment, Utilisateur
from app.services import deroulement
from app.services.seances import ErreurSeance


def ajouter(
    session: Session, moi: Utilisateur, seance_id: int, texte: str, duree_s: float
) -> TranscriptSegment:
    seance, role, _ = deroulement.salle(session, moi, seance_id)  # membre, sinon 404
    if role != "enseignant":
        raise ErreurSeance("hors_perimetre", "Seul l'enseignant du cours transcrit.")
    if seance.statut != "en_cours" or seance.debut_reel is None:
        raise ErreurSeance("transcription_fermee", "La transcription est ouverte pendant le cours.")
    texte = " ".join(texte.split())
    if not texte:
        raise ErreurSeance("segment_vide", "Segment vide.")
    debut = seance.debut_reel
    maintenant = horloge.maintenant()
    if debut.tzinfo is None:  # SQLite rend des dates naïves (UTC)
        maintenant = maintenant.replace(tzinfo=None)
    fin_s = max(0.0, (maintenant - debut).total_seconds())
    seg = TranscriptSegment(
        seance_id=seance_id, debut_s=max(0.0, fin_s - duree_s), fin_s=fin_s, texte=texte
    )
    session.add(seg)
    session.commit()
    session.refresh(seg)
    return seg


def lire(session: Session, moi: Utilisateur, seance_id: int) -> list[TranscriptSegment]:
    _, role, _ = deroulement.salle(session, moi, seance_id)
    if role != "enseignant":
        raise ErreurSeance("hors_perimetre", "La transcription brute est réservée à l'enseignant.")
    return list(
        session.exec(
            select(TranscriptSegment)
            .where(TranscriptSegment.seance_id == seance_id)
            .order_by(col(TranscriptSegment.fin_s), col(TranscriptSegment.id))
        ).all()
    )
