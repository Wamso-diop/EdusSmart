"""Déroulement d'une séance (SPEC F4, F5) : l'enseignant la démarre et la termine (heures réelles
enregistrées) ; à la fin, la présence de chaque étudiant des classes est calculée et enregistrée,
sans validation de l'enseignant (Boris, 14/12/2026)."""

from datetime import datetime, timedelta

from sqlmodel import Session, col, func, select

from app.core import horloge
from app.models import (
    CheckIn,
    Classe,
    Heartbeat,
    Presence,
    Role,
    ScanQR,
    Seance,
    SeanceClasse,
    Utilisateur,
    UtilisateurRole,
)
from app.services import comprehension as thermometre
from app.services import presence, qr
from app.services.audit import journaliser
from app.services.seances import ErreurSeance

OUVERTURE_AVANT = timedelta(minutes=10)  # « Rejoindre » actif 10 min avant (SPEC F4)
# Filet de sécurité (choix technique, pas une règle de l'école) : une séance que l'enseignant a
# oublié de terminer est close 30 min après sa fin prévue.
OUBLI = timedelta(minutes=30)


def _sienne(session: Session, enseignant: Utilisateur, seance_id: int) -> Seance:
    seance = session.get(Seance, seance_id)
    # Une séance d'un autre enseignant répond comme une séance inexistante.
    if seance is None or seance.enseignant_id != enseignant.id:
        raise ErreurSeance("seance_introuvable", "Séance introuvable.")
    return seance


def etudiants(session: Session, seance_id: int) -> list[Utilisateur]:
    """Étudiants et délégués actifs des classes de la séance (comptes validés ou importés)."""
    classes = session.exec(
        select(Classe)
        .join(SeanceClasse, col(SeanceClasse.classe_id) == Classe.id)
        .where(SeanceClasse.seance_id == seance_id)
    ).all()
    return etudiants_des_classes(session, list(classes))


def etudiants_des_classes(session: Session, classes: list[Classe]) -> list[Utilisateur]:
    """Étudiants et délégués actifs de ces classes (comptes validés ou importés)."""
    comptes = session.exec(
        select(Utilisateur)
        .join(UtilisateurRole, col(UtilisateurRole.utilisateur_id) == Utilisateur.id)
        .join(Role, col(Role.id) == UtilisateurRole.role_id)
        .where(
            col(Role.code).in_(["etudiant", "delegue"]),
            col(Utilisateur.actif).is_(True),
            col(Utilisateur.inscription_statut).is_distinct_from("en_attente"),
            col(Utilisateur.inscription_statut).is_distinct_from("refuse"),
        )
    ).all()
    dans = {(c.filiere_id, c.niveau) for c in classes}
    return sorted(
        {u.id: u for u in comptes if (u.filiere_id, u.niveau) in dans}.values(), key=lambda u: u.id
    )


def demarrer(session: Session, enseignant: Utilisateur, seance_id: int) -> Seance:
    seance = _sienne(session, enseignant, seance_id)
    if seance.statut != "planifiee":
        raise ErreurSeance("seance_figee", "Cette séance n'est plus à démarrer.")
    maintenant = horloge.maintenant()
    if maintenant < seance.debut_prevu - OUVERTURE_AVANT:
        raise ErreurSeance(
            "trop_tot", "La séance se démarre au plus tôt 10 minutes avant le début."
        )
    if maintenant >= seance.fin_prevue:
        raise ErreurSeance(
            "trop_tard", "L'heure de fin prévue est passée : faites reporter la séance."
        )
    seance.debut_reel, seance.statut = maintenant, "en_cours"
    journaliser(
        session, enseignant.id, "demarrer", "seance", seance_id, apres={"debut": maintenant}
    )
    session.commit()
    session.refresh(seance)
    return seance


def terminer(session: Session, enseignant: Utilisateur, seance_id: int) -> Seance:
    seance = _sienne(session, enseignant, seance_id)
    if seance.statut != "en_cours":
        raise ErreurSeance("seance_figee", "Seule une séance en cours peut être terminée.")
    _clore(session, seance, horloge.maintenant(), enseignant.id, "terminer")
    session.commit()
    session.refresh(seance)
    return seance


def cloturer_oubliees(session: Session) -> int:
    """Séances restées « en cours » 30 min après leur fin prévue : closes à l'heure de fin prévue,
    présences calculées comme si l'enseignant l'avait fait."""
    limite = horloge.maintenant() - OUBLI
    oubliees = session.exec(
        select(Seance).where(Seance.statut == "en_cours", Seance.fin_prevue <= limite)
    ).all()
    for seance in oubliees:
        _clore(
            session, seance, max(seance.fin_prevue, seance.debut_reel), None, "cloture automatique"
        )
    session.commit()
    return len(oubliees)


def _clore(session: Session, seance: Seance, fin, acteur_id: int | None, action: str) -> None:
    seance.fin_reelle, seance.statut = fin, "terminee"
    thermometre.oublier(seance.id)
    bilan = {}
    if seance.fin_reelle > seance.debut_reel:
        for etu in etudiants(session, seance.id):
            bilan[etu.id] = _enregistrer(session, seance, etu.id)
    journaliser(
        session, acteur_id, action, "seance", seance.id,
        apres={"fin": seance.fin_reelle, "presences": bilan},
    )  # fmt: skip


def _enregistrer(session: Session, seance: Seance, etudiant_id: int) -> str:
    filtre = (col(Heartbeat.seance_id) == seance.id, col(Heartbeat.etudiant_id) == etudiant_id)
    signaux = [
        presence.Signal(h.horodatage, h.visible)
        for h in session.exec(select(Heartbeat).where(*filtre))
    ]
    checks = [
        presence.CheckIn(c.envoye_a, c.repondu_a)
        for c in session.exec(
            select(CheckIn).where(
                CheckIn.seance_id == seance.id, CheckIn.etudiant_id == etudiant_id
            )
        )
    ]
    scan = session.exec(
        select(ScanQR.horodatage).where(
            ScanQR.seance_id == seance.id, ScanQR.etudiant_id == etudiant_id
        )
    ).first()
    r = presence.calculer(
        seance.debut_reel, seance.fin_reelle, signaux, checks, en_salle_depuis=scan
    )
    ligne = session.exec(
        select(Presence).where(Presence.seance_id == seance.id, Presence.etudiant_id == etudiant_id)
    ).first() or Presence(seance_id=seance.id, etudiant_id=etudiant_id, statut=r.statut)
    ligne.minutes_actives, ligne.taux, ligne.statut, ligne.arrive_a = (
        r.minutes_actives, r.taux, r.statut, r.arrive_a,
    )  # fmt: skip
    ligne.calcule_le = horloge.maintenant()
    session.add(ligne)
    return r.statut


def salle(session: Session, moi: Utilisateur, seance_id: int) -> tuple[Seance, str, str | None]:
    """Séance, rôle de l'utilisateur dans la salle, et nom de la salle Jitsi s'il peut y entrer :
    l'enseignant dès 10 min avant le début, l'étudiant une fois la séance démarrée."""
    seance = session.get(Seance, seance_id)
    if seance is None or seance.statut == "annulee":
        raise ErreurSeance("seance_introuvable", "Séance introuvable.")
    if seance.enseignant_id == moi.id:
        ouverte = seance.statut == "en_cours" or (
            seance.statut == "planifiee"
            and horloge.maintenant() >= seance.debut_prevu - OUVERTURE_AVANT
        )
        return seance, "enseignant", seance.jitsi_room if ouverte else None
    if moi.id in {e.id for e in etudiants(session, seance_id)}:
        # Séance en salle : pas de salle Jitsi (jitsi_room vide), l'étudiant scanne le QR code.
        return seance, "etudiant", seance.jitsi_room if seance.statut == "en_cours" else None
    raise ErreurSeance("seance_introuvable", "Séance introuvable.")


PRESENTIEL = ("salle", "hybride")
CONNECTE = timedelta(seconds=75)  # un signal toutes les 30 s : deux manqués, la page est partie


def participants(session: Session, moi: Utilisateur, seance_id: int) -> tuple[int, list[dict]]:
    """Effectif de la classe et étudiants avec leur état « page ouverte ». L'enseignant voit
    toute la classe ; un étudiant ne voit que les camarades connectés (les absents ne sont pas
    exposés à la classe)."""
    seance, role, _ = salle(session, moi, seance_id)
    classe = etudiants(session, seance_id)
    derniers = dict(
        session.exec(
            select(Heartbeat.etudiant_id, func.max(Heartbeat.horodatage))
            .where(Heartbeat.seance_id == seance_id)
            .group_by(col(Heartbeat.etudiant_id))
        ).all()
    )
    maintenant = horloge.maintenant()

    def en_ligne(u: Utilisateur) -> bool:
        t = derniers.get(u.id)
        if t is None or seance.statut != "en_cours":
            return False
        return maintenant - (t if t.tzinfo else t.replace(tzinfo=maintenant.tzinfo)) <= CONNECTE

    liste = [{"nom": f"{u.prenom} {u.nom}", "en_ligne": en_ligne(u), "moi": u.id == moi.id}
             for u in classe]  # fmt: skip
    if role != "enseignant":
        liste = [p for p in liste if p["en_ligne"]]
    liste.sort(key=lambda p: (not p["en_ligne"], p["nom"]))
    return len(classe), liste


def comprehension(session: Session, enseignant: Utilisateur, seance_id: int) -> dict[str, int]:
    """Total anonyme des avis « Vous suivez ? » de sa séance."""
    _sienne(session, enseignant, seance_id)
    return thermometre.bilan(seance_id, horloge.maintenant())


def code_qr(session: Session, enseignant: Utilisateur, seance_id: int) -> tuple[str, int]:
    """Jeton du QR code à afficher en salle, et secondes avant le suivant."""
    seance = _sienne(session, enseignant, seance_id)
    if seance.mode not in PRESENTIEL or seance.statut != "en_cours":
        raise ErreurSeance("qr_indisponible", "Le QR code s'affiche pendant une séance en salle.")
    return qr.jeton(seance_id, horloge.maintenant())


def scanner(session: Session, etudiant: Utilisateur, seance_id: int, jeton: str) -> datetime:
    """Enregistre l'arrivée en salle ; un nouveau scan ne change pas l'heure du premier."""
    seance = session.get(Seance, seance_id)
    if seance is None or etudiant.id not in {e.id for e in etudiants(session, seance_id)}:
        raise ErreurSeance("seance_introuvable", "Séance introuvable.")
    if seance.mode not in PRESENTIEL or seance.statut != "en_cours":
        raise ErreurSeance("qr_indisponible", "Cette séance n'accepte pas de scan maintenant.")
    maintenant = horloge.maintenant()
    if not qr.valide(seance_id, jeton, maintenant):
        raise ErreurSeance("qr_expire", "Ce QR code a expiré : scannez celui affiché maintenant.")
    deja = session.exec(
        select(ScanQR).where(ScanQR.seance_id == seance_id, ScanQR.etudiant_id == etudiant.id)
    ).first()
    if deja:
        return deja.horodatage
    session.add(ScanQR(seance_id=seance_id, etudiant_id=etudiant.id, horodatage=maintenant))
    session.commit()
    return maintenant
