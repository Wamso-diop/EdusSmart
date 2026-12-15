"""Discussion et questions votées de la salle de cours (SPEC F4) : l'enseignant et la classe de
la séance écrivent pendant le cours, et relisent après."""

from sqlmodel import Session, col, func, select

from app.core import horloge
from app.models import MessageSalle, QuestionSalle, Utilisateur, VoteQuestion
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


def _en_cours(session: Session, moi: Utilisateur, seance_id: int) -> str:
    """Rôle de moi dans la séance en cours (« enseignant » ou « etudiant »)."""
    seance, role, _ = deroulement.salle(session, moi, seance_id)
    if seance.statut != "en_cours":
        raise ErreurSeance("discussion_fermee", "Les questions sont ouvertes pendant le cours.")
    return role


def _question(session: Session, seance_id: int, question_id: int) -> QuestionSalle:
    q = session.get(QuestionSalle, question_id)
    if q is None or q.seance_id != seance_id:
        raise ErreurSeance("question_introuvable", "Question introuvable.")
    return q


def poser(session: Session, moi: Utilisateur, seance_id: int, texte: str) -> QuestionSalle:
    if _en_cours(session, moi, seance_id) != "etudiant":
        raise ErreurSeance("hors_perimetre", "Seuls les étudiants posent des questions.")
    texte = texte.strip()
    if not texte:
        raise ErreurSeance("message_vide", "Écrivez votre question.")
    q = QuestionSalle(seance_id=seance_id, auteur_id=moi.id, texte=texte)
    session.add(q)
    session.commit()
    session.refresh(q)
    return q


def voter(session: Session, moi: Utilisateur, seance_id: int, question_id: int, oui: bool) -> None:
    """Soutenir une question d'un autre étudiant, ou retirer son soutien (sans effet si répété)."""
    if _en_cours(session, moi, seance_id) != "etudiant":
        raise ErreurSeance("hors_perimetre", "Seuls les étudiants votent.")
    q = _question(session, seance_id, question_id)
    if q.auteur_id == moi.id:
        raise ErreurSeance("vote_propre_question", "Vous ne votez pas pour votre propre question.")
    vote = session.get(VoteQuestion, (question_id, moi.id))
    if oui and vote is None:
        session.add(VoteQuestion(question_id=question_id, etudiant_id=moi.id))
    elif not oui and vote is not None:
        session.delete(vote)
    session.commit()


def repondre(session: Session, moi: Utilisateur, seance_id: int, question_id: int) -> None:
    if _en_cours(session, moi, seance_id) != "enseignant":
        raise ErreurSeance("hors_perimetre", "Seul l'enseignant marque une question répondue.")
    q = _question(session, seance_id, question_id)
    if q.repondue_le is None:
        q.repondue_le = horloge.maintenant()
        session.commit()


def questions(session: Session, moi: Utilisateur, seance_id: int) -> list[dict]:
    """Questions de la séance : sans réponse d'abord, les plus votées en tête."""
    deroulement.salle(session, moi, seance_id)
    votes = func.count(col(VoteQuestion.etudiant_id))
    lignes = session.exec(
        select(QuestionSalle, Utilisateur, votes)
        .join(Utilisateur, col(Utilisateur.id) == QuestionSalle.auteur_id)
        .outerjoin(VoteQuestion, col(VoteQuestion.question_id) == QuestionSalle.id)
        .where(QuestionSalle.seance_id == seance_id)
        .group_by(col(QuestionSalle.id))
        .order_by(col(QuestionSalle.repondue_le).is_not(None), votes.desc(), col(QuestionSalle.id))
    ).all()
    miens = set(
        session.exec(
            select(VoteQuestion.question_id)
            .join(QuestionSalle, col(QuestionSalle.id) == VoteQuestion.question_id)
            .where(QuestionSalle.seance_id == seance_id, VoteQuestion.etudiant_id == moi.id)
        ).all()
    )
    return [
        {
            "id": q.id,
            "texte": q.texte,
            "auteur": f"{u.prenom} {u.nom}",
            "moi": u.id == moi.id,
            "votes": n,
            "mon_vote": q.id in miens,
            "repondue": q.repondue_le is not None,
            "cree_le": q.cree_le,
        }  # fmt: skip
        for q, u, n in lignes
    ]
