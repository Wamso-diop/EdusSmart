"""Planification des séances (SPEC F3) : création, report, annulation, conflits.

Périmètre : le chef de département planifie pour les classes des filières de son département ;
l'administrateur partout. Une séance active (planifiée ou en cours) bloque son créneau pour son
enseignant, ses classes et sa salle. Les heures sont libres (Boris, 14/12/2026).
"""

import secrets
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlmodel import Session, col, func, or_, select

from app.core import horloge
from app.core.config import get_settings
from app.models import (
    EC,
    UE,
    UEEC,
    ChefDepartement,
    Classe,
    Filiere,
    Presence,
    ResponsableFiliere,
    Seance,
    SeanceClasse,
    Utilisateur,
)
from app.models.planning import MODES, TYPES
from app.services.audit import journaliser

DOUALA = ZoneInfo("Africa/Douala")
ACTIVES = ("planifiee", "en_cours")
DUREE_MAX_H = 8


class ErreurSeance(Exception):
    """Refus présentable à l'utilisateur ; le code est stable pour le frontend."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _plage(s: Seance) -> str:
    """« du 11/01 à 08 h 00 au 11/01 à 10 h 00 », en heure de Douala."""
    f = "%d/%m à %H h %M"
    return f"du {s.debut_prevu.astimezone(DOUALA):{f}} au {s.fin_prevue.astimezone(DOUALA):{f}}"


def classe(session: Session, filiere_id: int, niveau: int) -> Classe:
    """La classe de l'année en cours ; créée à la première séance (pas d'inscription séparée)."""
    annee = get_settings().annee_academique
    c = session.exec(
        select(Classe).where(
            Classe.filiere_id == filiere_id,
            Classe.niveau == niveau,
            Classe.annee_academique == annee,
        )
    ).first()
    if c is None:
        c = Classe(filiere_id=filiere_id, niveau=niveau, annee_academique=annee)
        session.add(c)
        session.flush()
    return c


def departements_geres(session: Session, acteur: Utilisateur) -> set[int] | None:
    """Départements où l'acteur planifie ; None = tous (administrateur)."""
    if "admin" in acteur.codes_roles:
        return None
    return set(
        session.exec(
            select(ChefDepartement.departement_id).where(
                ChefDepartement.utilisateur_id == acteur.id
            )
        ).all()
    )


def _verifier_creneau(debut: datetime, fin: datetime) -> tuple[datetime, datetime]:
    if debut.tzinfo is None or fin.tzinfo is None:
        raise ErreurSeance("date_sans_fuseau", "Les heures doivent préciser leur fuseau horaire.")
    debut, fin = debut.astimezone(UTC), fin.astimezone(UTC)
    if fin <= debut:
        raise ErreurSeance("creneau_invalide", "La fin doit être après le début.")
    if (fin - debut).total_seconds() > DUREE_MAX_H * 3600:
        raise ErreurSeance("creneau_invalide", f"Une séance dure au plus {DUREE_MAX_H} heures.")
    if debut < horloge.maintenant():
        raise ErreurSeance("creneau_passe", "On ne planifie pas une séance dans le passé.")
    return debut, fin


def _conflits(
    session: Session,
    debut: datetime,
    fin: datetime,
    enseignant: Utilisateur,
    classe_ids: list[int],
    salle: str | None,
    sauf: int | None = None,
) -> None:
    """Refuse le créneau s'il chevauche une séance active de l'enseignant, d'une classe ou de la
    salle. Deux séances qui se touchent (10 h-12 h puis 12 h-14 h) ne sont pas en conflit."""
    chevauche = (
        select(Seance)
        .where(col(Seance.statut).in_(ACTIVES), Seance.debut_prevu < fin, Seance.fin_prevue > debut)
        .order_by(col(Seance.debut_prevu))
    )
    if sauf is not None:
        chevauche = chevauche.where(Seance.id != sauf)

    autre = session.exec(chevauche.where(Seance.enseignant_id == enseignant.id)).first()
    if autre:
        raise ErreurSeance(
            "conflit_enseignant",
            f"{enseignant.prenom} {enseignant.nom} a déjà une séance {_plage(autre)}.",
        )
    autre = session.exec(
        chevauche.join(SeanceClasse, col(SeanceClasse.seance_id) == Seance.id).where(
            col(SeanceClasse.classe_id).in_(classe_ids)
        )
    ).first()
    if autre:
        raise ErreurSeance(
            "conflit_classe",
            f"La classe a déjà une séance {_plage(autre)}.",
        )
    if salle:
        autre = session.exec(
            chevauche.where(func.lower(Seance.salle) == salle.lower())  # sans jokers LIKE
        ).first()
        if autre:
            raise ErreurSeance(
                "conflit_salle",
                f"La salle {salle} est occupée {_plage(autre)}.",
            )


def planifier(
    session: Session,
    acteur: Utilisateur,
    *,
    ec_id: int,
    type: str,
    enseignant_id: int,
    classes: list[tuple[int, int]],  # (filière, niveau)
    debut: datetime,
    fin: datetime,
    mode: str,
    salle: str | None = None,
) -> Seance:
    if type not in TYPES:
        raise ErreurSeance("type_invalide", "Le type doit être CM, TD ou TP.")
    if mode not in MODES:
        raise ErreurSeance("mode_invalide", "Le mode doit être en ligne, en salle ou hybride.")
    salle = " ".join(salle.split()) if salle else None
    if mode != "en_ligne" and not salle:
        raise ErreurSeance(
            "salle_manquante", "Précisez la salle pour une séance en salle ou hybride."
        )
    if not classes:
        raise ErreurSeance("classe_manquante", "Choisissez au moins une classe.")
    debut, fin = _verifier_creneau(debut, fin)

    ec = session.get(EC, ec_id)
    if ec is None:
        raise ErreurSeance("ec_introuvable", "EC introuvable.")
    if getattr(ec, type.lower()) <= 0:
        raise ErreurSeance(
            "type_hors_grille", f"La grille ne prévoit pas d'heures de {type} pour cet EC."
        )
    enseignant = session.get(Utilisateur, enseignant_id)
    if enseignant is None or "enseignant" not in enseignant.codes_roles:
        raise ErreurSeance("enseignant_introuvable", "Ce compte n'est pas un enseignant.")

    perimetre = departements_geres(session, acteur)
    retenues: list[Classe] = []
    for filiere_id, niveau in dict.fromkeys(classes):
        filiere = session.get(Filiere, filiere_id)
        if filiere is None:
            raise ErreurSeance("filiere_introuvable", "Filière introuvable.")
        if perimetre is not None and filiere.departement_id not in perimetre:
            raise ErreurSeance(
                "hors_perimetre", f"{filiere.nom} ne relève pas de votre département."
            )
        semestres = (2 * niveau - 1, 2 * niveau)
        au_programme = session.exec(
            select(UE.id)
            .join(UEEC, col(UEEC.ue_id) == UE.id)
            .where(
                UE.filiere_id == filiere_id,
                col(UE.semestre).in_(semestres),
                UEEC.ec_id == ec_id,
            )
        ).first()
        if not au_programme:
            raise ErreurSeance(
                "ec_hors_programme",
                f"{ec.code} n'est pas au programme de {filiere.nom}, niveau {niveau}.",
            )
        retenues.append(classe(session, filiere_id, niveau))

    _conflits(session, debut, fin, enseignant, [c.id for c in retenues], salle)
    seance = Seance(
        ec_id=ec_id,
        enseignant_id=enseignant_id,
        type=type,
        debut_prevu=debut,
        fin_prevue=fin,
        mode=mode,
        salle=salle,
        # Nom de salle Jitsi imprévisible : on ne rejoint pas un cours en devinant son nom.
        jitsi_room=None if mode == "salle" else f"edusmart-{secrets.token_urlsafe(12)}",
        cree_par=acteur.id,
    )
    session.add(seance)
    session.flush()
    for c in retenues:
        session.add(SeanceClasse(seance_id=seance.id, classe_id=c.id))
    journaliser(
        session,
        acteur.id,
        "planifier",
        "seance",
        seance.id,
        apres={
            "ec_id": ec_id,
            "type": type,
            "debut": debut,
            "fin": fin,
            "classes": [c.id for c in retenues],
        },
    )
    session.commit()
    session.refresh(seance)
    return seance


def _seance_geree(session: Session, acteur: Utilisateur, seance_id: int) -> Seance:
    seance = session.get(Seance, seance_id)
    if seance is None:
        raise ErreurSeance("seance_introuvable", "Séance introuvable.")
    perimetre = departements_geres(session, acteur)
    if perimetre is not None:
        deps = session.exec(
            select(Filiere.departement_id)
            .join(Classe, col(Classe.filiere_id) == Filiere.id)
            .join(SeanceClasse, col(SeanceClasse.classe_id) == Classe.id)
            .where(SeanceClasse.seance_id == seance_id)
        ).all()
        if not set(deps) <= perimetre:
            # Même réponse qu'une séance inexistante : on ne révèle pas les autres départements.
            raise ErreurSeance("seance_introuvable", "Séance introuvable.")
    if seance.statut != "planifiee":
        raise ErreurSeance(
            "seance_figee", "Seule une séance planifiée peut être reportée ou annulée."
        )
    return seance


def _motif(motif: str) -> str:
    motif = " ".join(motif.split())
    if len(motif) < 3:
        raise ErreurSeance("motif_manquant", "Indiquez le motif (3 caractères au moins).")
    return motif[:300]


def reporter(
    session: Session,
    acteur: Utilisateur,
    seance_id: int,
    debut: datetime,
    fin: datetime,
    motif: str,
) -> Seance:
    seance = _seance_geree(session, acteur, seance_id)
    motif = _motif(motif)
    debut, fin = _verifier_creneau(debut, fin)
    classe_ids = list(
        session.exec(
            select(SeanceClasse.classe_id).where(SeanceClasse.seance_id == seance_id)
        ).all()
    )
    enseignant = session.get(Utilisateur, seance.enseignant_id)
    _conflits(session, debut, fin, enseignant, classe_ids, seance.salle, sauf=seance_id)
    avant = {"debut": seance.debut_prevu, "fin": seance.fin_prevue}
    seance.debut_prevu, seance.fin_prevue, seance.motif = debut, fin, motif
    journaliser(
        session, acteur.id, "reporter", "seance", seance_id, avant=avant,
        apres={"debut": debut, "fin": fin, "motif": motif},
    )  # fmt: skip
    session.commit()
    session.refresh(seance)
    return seance


def annuler(session: Session, acteur: Utilisateur, seance_id: int, motif: str) -> Seance:
    seance = _seance_geree(session, acteur, seance_id)
    seance.statut, seance.motif = "annulee", _motif(motif)
    journaliser(
        session, acteur.id, "annuler", "seance", seance_id, avant={"statut": "planifiee"},
        apres={"statut": "annulee", "motif": seance.motif},
    )  # fmt: skip
    session.commit()
    session.refresh(seance)
    return seance


def classe_suivie(session: Session, acteur: Utilisateur, filiere_id: int, niveau: int) -> Filiere:
    """La classe filière + niveau relève-t-elle du suivi de l'acteur ? (scolarité, admin : tout ;
    chef : ses départements ; responsable : ses filières)"""
    filiere = session.get(Filiere, filiere_id)
    if filiere is None:
        raise ErreurSeance("filiere_introuvable", "Filière introuvable.")
    roles = set(acteur.codes_roles)
    if not roles & {"admin", "scolarite"}:
        autorise = False
        if "chef_departement" in roles:
            autorise = filiere.departement_id in (departements_geres(session, acteur) or set())
        if not autorise and "resp_filiere" in roles:
            autorise = session.get(ResponsableFiliere, (acteur.id, filiere_id)) is not None
        if not autorise:
            raise ErreurSeance("hors_perimetre", f"{filiere.nom} ne relève pas de votre périmètre.")
    if not filiere.niveau_min <= niveau <= filiere.niveau_max:
        raise ErreurSeance(
            "niveau_invalide",
            f"{filiere.nom} va du niveau {filiere.niveau_min} au niveau {filiere.niveau_max}.",
        )
    return filiere


def bilan_heures(session: Session, acteur: Utilisateur, filiere_id: int, niveau: int) -> list[dict]:
    """Heures par EC et par type pour la classe de l'année : prévues par la grille, réalisées
    (séances non annulées déjà finies) et planifiées (à venir)."""
    classe_suivie(session, acteur, filiere_id, niveau)

    lignes = session.exec(
        select(EC, UE.semestre)
        .join(UEEC, col(UEEC.ec_id) == EC.id)
        .join(UE, col(UE.id) == UEEC.ue_id)
        .where(UE.filiere_id == filiere_id, col(UE.semestre).in_([2 * niveau - 1, 2 * niveau]))
        .order_by(col(UE.semestre), col(EC.code))
    ).all()
    la_classe = session.exec(
        select(Classe).where(
            Classe.filiere_id == filiere_id,
            Classe.niveau == niveau,
            Classe.annee_academique == get_settings().annee_academique,
        )
    ).first()
    faites: dict[tuple[int, str], float] = {}
    a_venir: dict[tuple[int, str], float] = {}
    if la_classe:
        maintenant = horloge.maintenant()
        for se in session.exec(
            select(Seance)
            .join(SeanceClasse, col(SeanceClasse.seance_id) == Seance.id)
            .where(SeanceClasse.classe_id == la_classe.id, Seance.statut != "annulee")
        ).all():
            cible = faites if se.fin_prevue <= maintenant else a_venir
            cle = (se.ec_id, se.type)
            cible[cle] = cible.get(cle, 0) + (se.fin_prevue - se.debut_prevu).total_seconds() / 3600

    bilan, vus = [], set()
    for ec, semestre in lignes:
        if ec.id in vus:  # un EC rattaché deux fois à la même filière n'est compté qu'une fois
            continue
        vus.add(ec.id)
        for t in TYPES:
            prevu = getattr(ec, t.lower())
            cle = (ec.id, t)
            if prevu or cle in faites or cle in a_venir:
                bilan.append({
                    "ec_id": ec.id, "code": ec.code, "intitule": ec.intitule, "semestre": semestre,
                    "type": t, "prevu": prevu, "realise": round(faites.get(cle, 0), 2),
                    "planifie": round(a_venir.get(cle, 0), 2),
                })  # fmt: skip
    return bilan


def alertes_absences(
    session: Session, acteur: Utilisateur, filiere_id: int, niveau: int
) -> list[tuple[Utilisateur, EC, int]]:
    """Étudiants de la classe qui dépassent le seuil d'absences non justifiées dans un EC, sur
    les séances de l'année en cours (SPEC F5). Les plus absents d'abord."""
    classe_suivie(session, acteur, filiere_id, niveau)
    n = func.count(col(Presence.id))
    return [
        (u, e, nombre)
        for u, e, nombre in session.exec(
            select(Utilisateur, EC, n)
            .join(Presence, col(Presence.etudiant_id) == Utilisateur.id)
            .join(Seance, col(Seance.id) == Presence.seance_id)
            .join(SeanceClasse, col(SeanceClasse.seance_id) == Seance.id)
            .join(Classe, col(Classe.id) == SeanceClasse.classe_id)
            .join(EC, col(EC.id) == Seance.ec_id)
            .where(
                Presence.statut == "absent",
                Classe.filiere_id == filiere_id,
                Classe.niveau == niveau,
                Classe.annee_academique == get_settings().annee_academique,
                Utilisateur.filiere_id == filiere_id,
                Utilisateur.niveau == niveau,
            )
            .group_by(col(Utilisateur.id), col(EC.id))
            .having(n > get_settings().seuil_absences)
            .order_by(n.desc(), col(Utilisateur.nom), col(EC.code))
        ).all()
    ]


def visibles(session: Session, moi: Utilisateur, du: datetime, au: datetime) -> list[Seance]:
    """Séances qui commencent dans [du, au[ et que chacun peut voir : l'étudiant sa classe,
    l'enseignant ses séances, le responsable ses filières, le chef son département, la
    scolarité et l'administrateur toute l'école."""
    requete = (
        select(Seance)
        .where(Seance.debut_prevu >= du, Seance.debut_prevu < au)
        .order_by(col(Seance.debut_prevu))
    )
    roles = set(moi.codes_roles)
    if not roles & {"admin", "scolarite"}:
        classes = select(SeanceClasse.seance_id).join(
            Classe, col(Classe.id) == SeanceClasse.classe_id
        )
        conditions = []
        if roles & {"etudiant", "delegue"} and moi.filiere_id and moi.niveau:
            conditions.append(
                col(Seance.id).in_(
                    classes.where(
                        Classe.filiere_id == moi.filiere_id,
                        Classe.niveau == moi.niveau,
                        Classe.annee_academique == get_settings().annee_academique,
                    )
                )
            )
        if "enseignant" in roles:
            conditions.append(Seance.enseignant_id == moi.id)
        if "resp_filiere" in roles:
            filieres = select(ResponsableFiliere.filiere_id).where(
                ResponsableFiliere.utilisateur_id == moi.id
            )
            conditions.append(
                col(Seance.id).in_(classes.where(col(Classe.filiere_id).in_(filieres)))
            )
        if "chef_departement" in roles:
            deps = select(ChefDepartement.departement_id).where(
                ChefDepartement.utilisateur_id == moi.id
            )
            filieres = select(Filiere.id).where(col(Filiere.departement_id).in_(deps))
            conditions.append(
                col(Seance.id).in_(classes.where(col(Classe.filiere_id).in_(filieres)))
            )
        if not conditions:
            return []
        requete = requete.where(or_(*conditions))
    return list(session.exec(requete).all())
