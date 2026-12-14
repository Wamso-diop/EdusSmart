"""Connexion, sessions (jetons de rafraîchissement) et mots de passe (SPEC F1).

Les routes ne font que traduire ces fonctions en HTTP : toute la logique testable est ici.
"""

import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlmodel import Session, col, select, update

from app.core import horloge, security
from app.core.config import get_settings
from app.models import JetonRafraichissement, Utilisateur
from app.services.audit import journaliser
from app.services.limiteur import LimiteurIP
from app.services.mots_de_passe import erreurs_mot_de_passe


class ErreurAuth(Exception):
    """Erreur présentable à l'utilisateur ; le code est stable pour le frontend."""

    code = "erreur"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class IdentifiantsInvalides(ErreurAuth):
    code = "identifiants_invalides"

    def __init__(self):
        # Une seule réponse pour un compte inconnu, un mauvais mot de passe et un compte bloqué :
        # rien ne permet de savoir si un matricule existe (audit de sécurité, M1).
        super().__init__(
            "Matricule, e-mail ou mot de passe incorrect. Après plusieurs essais, la connexion "
            f"est bloquée {get_settings().verrou_min} minutes."
        )


class SessionInvalide(ErreurAuth):
    code = "session_invalide"

    def __init__(self):
        super().__init__("Votre session a expiré. Reconnectez-vous.")


class MotDePasseRefuse(ErreurAuth):
    code = "mot_de_passe_refuse"

    def __init__(self, raisons: list[str]):
        super().__init__(" ".join(raisons))
        self.raisons = raisons


@dataclass
class NouvelleSession:
    jeton_acces: str
    expire_dans: int
    jeton_rafraichissement: str  # clair : remis une seule fois au navigateur (cookie httpOnly)
    utilisateur: Utilisateur


def normaliser(identifiant: str) -> str:
    """E-mail en minuscules, matricule en majuscules (19g00123 = 19G00123)."""
    ident = identifiant.strip()
    return ident.lower() if "@" in ident else ident.upper()


def trouver(session: Session, identifiant: str) -> Utilisateur | None:
    ident = normaliser(identifiant)
    if not ident:
        return None
    champ = Utilisateur.email if "@" in ident else Utilisateur.matricule
    return session.exec(select(Utilisateur).where(champ == ident)).first()


_par_appareil: LimiteurIP | None = None


def _echecs_par_appareil() -> LimiteurIP:
    """Échecs par couple (adresse IP, identifiant), sur la durée du verrou : un tiers qui connaît
    un matricule ne bloque que lui-même, pas l'étudiant (audit de sécurité, M2)."""
    global _par_appareil
    if _par_appareil is None:
        s = get_settings()
        _par_appareil = LimiteurIP(s.echecs_appareil_max, fenetre_s=s.verrou_min * 60)
    return _par_appareil


def oublier_echecs(identifiant: str) -> None:
    """Après une réinitialisation : les blocages par appareil de ce compte sont levés."""
    _echecs_par_appareil().oublier(f"|{normaliser(identifiant)}")


def authentifier(
    session: Session, identifiant: str, mot_de_passe: str, ip: str = "inconnue"
) -> Utilisateur:
    s = get_settings()
    cle = f"{ip}|{normaliser(identifiant)}"
    u = trouver(session, identifiant)
    bloque = _echecs_par_appareil().bloque(cle) or (
        u is not None
        and u.verrouille_jusqua is not None
        and u.verrouille_jusqua > horloge.maintenant()
    )
    if u is None or not u.actif or bloque:
        security.verifier_a_vide(mot_de_passe)  # même durée de réponse dans tous les cas
        if u is None or not u.actif:
            _echecs_par_appareil().echec(cle)
        raise IdentifiantsInvalides()

    valide, nouveau_hache = security.verifier(mot_de_passe, u.mot_de_passe_hash)
    if not valide:
        _echecs_par_appareil().echec(cle)
        # Incrément atomique : des essais parallèles ne dépassent pas le seuil (audit, B4).
        echecs = session.exec(
            update(Utilisateur)
            .where(col(Utilisateur.id) == u.id)
            .values(echecs_connexion=Utilisateur.echecs_connexion + 1)
            .returning(Utilisateur.echecs_connexion)
        ).scalar_one()
        if echecs >= s.echecs_max:
            session.exec(
                update(Utilisateur)
                .where(col(Utilisateur.id) == u.id)
                .values(
                    echecs_connexion=0,
                    verrouille_jusqua=horloge.maintenant() + timedelta(minutes=s.verrou_min),
                )
            )
            journaliser(session, None, "compte.verrouille", "utilisateur", u.id)
        session.commit()
        raise IdentifiantsInvalides()

    u.echecs_connexion = 0
    u.verrouille_jusqua = None
    if nouveau_hache:
        u.mot_de_passe_hash = nouveau_hache
    session.add(u)
    session.commit()
    session.refresh(u)
    return u


def ouvrir_session(session: Session, u: Utilisateur, famille: str | None = None) -> NouvelleSession:
    """Émet un jeton d'accès et un jeton de rafraîchissement (nouvelle famille par défaut)."""
    clair, empreinte = security.nouveau_jeton_rafraichissement()
    session.add(
        JetonRafraichissement(
            utilisateur_id=u.id,
            empreinte=empreinte,
            famille=famille or uuid.uuid4().hex,
            expire_le=horloge.maintenant() + timedelta(days=get_settings().refresh_jours),
        )
    )
    session.commit()
    session.refresh(u)
    acces, duree = security.creer_jeton_acces(u.id, u.codes_roles, u.doit_changer_mdp)
    return NouvelleSession(acces, duree, clair, u)


DELAI_DE_GRACE = timedelta(seconds=60)


def revoquer_famille(session: Session, famille: str, motif: str) -> None:
    session.exec(
        update(JetonRafraichissement)
        .where(col(JetonRafraichissement.famille) == famille)
        .where(col(JetonRafraichissement.revoque_le).is_(None))
        .values(revoque_le=horloge.maintenant(), motif=motif)
    )


def revoquer_tout(session: Session, utilisateur_id: int, motif: str = "mot_de_passe") -> None:
    session.exec(
        update(JetonRafraichissement)
        .where(col(JetonRafraichissement.utilisateur_id) == utilisateur_id)
        .where(col(JetonRafraichissement.revoque_le).is_(None))
        .values(revoque_le=horloge.maintenant(), motif=motif)
    )


def _famille_active(session: Session, famille: str) -> bool:
    maintenant = horloge.maintenant()
    return (
        session.exec(
            select(JetonRafraichissement.id)
            .where(JetonRafraichissement.famille == famille)
            .where(col(JetonRafraichissement.revoque_le).is_(None))
            .where(JetonRafraichissement.expire_le > maintenant)
        ).first()
        is not None
    )


def rafraichir(session: Session, clair: str | None) -> NouvelleSession:
    """Rotation : le jeton présenté est révoqué et remplacé.

    - Délai de grâce : un jeton remplacé il y a moins de 60 s, dans une session encore active,
      est accepté (deux onglets au démarrage, réponse perdue sur réseau lent).
    - Au-delà, un jeton remplacé qui revient a été copié : toute la session est révoquée.
    - Un jeton révoqué pour une autre raison (déconnexion, mot de passe) est simplement refusé.
    """
    if not clair:
        raise SessionInvalide()
    jeton = session.exec(
        select(JetonRafraichissement).where(
            JetonRafraichissement.empreinte == security.empreinte(clair)
        )
    ).first()
    if jeton is None:
        raise SessionInvalide()
    u = session.get(Utilisateur, jeton.utilisateur_id)
    if u is None or not u.actif or jeton.expire_le <= horloge.maintenant():
        raise SessionInvalide()

    if jeton.revoque_le is None:
        # Révocation atomique : de deux requêtes simultanées, une seule la réussit (audit, M4).
        marque = session.exec(
            update(JetonRafraichissement)
            .where(col(JetonRafraichissement.id) == jeton.id)
            .where(col(JetonRafraichissement.revoque_le).is_(None))
            .values(revoque_le=horloge.maintenant(), motif="rotation")
        )
        if marque.rowcount == 1:
            return ouvrir_session(session, u, famille=jeton.famille)
        session.refresh(jeton)

    # Session déjà fermée (déconnexion, mot de passe) : refus simple, sans alerte.
    if jeton.motif == "rotation" and _famille_active(session, jeton.famille):
        if horloge.maintenant() - jeton.revoque_le <= DELAI_DE_GRACE:
            return ouvrir_session(session, u, famille=jeton.famille)
        revoquer_famille(session, jeton.famille, "reutilisation")
        journaliser(session, u.id, "session.reutilisation", "utilisateur", u.id)
        session.commit()
    raise SessionInvalide()


def fermer_session(session: Session, clair: str | None) -> None:
    if not clair:
        return
    jeton = session.exec(
        select(JetonRafraichissement).where(
            JetonRafraichissement.empreinte == security.empreinte(clair)
        )
    ).first()
    if jeton:
        revoquer_famille(session, jeton.famille, "deconnexion")
        session.commit()


def invalider_jetons_acces(u: Utilisateur) -> None:
    """Les JWT d'accès émis avant cet instant seront refusés."""
    u.jetons_valides_apres = horloge.maintenant()


def changer_mot_de_passe(
    session: Session, u: Utilisateur, actuel: str, nouveau: str
) -> NouvelleSession:
    valide, _ = security.verifier(actuel, u.mot_de_passe_hash)
    if not valide:
        raise MotDePasseRefuse(["Le mot de passe actuel est incorrect."])
    raisons = erreurs_mot_de_passe(nouveau, u.matricule, u.email)
    if nouveau == actuel:
        raisons.append("Le nouveau mot de passe doit être différent de l'actuel.")
    if raisons:
        raise MotDePasseRefuse(raisons)
    u.mot_de_passe_hash = security.hacher(nouveau)
    u.doit_changer_mdp = False
    invalider_jetons_acces(u)
    revoquer_tout(session, u.id)
    journaliser(session, u.id, "compte.mot_de_passe_change", "utilisateur", u.id)
    session.add(u)
    session.commit()
    return ouvrir_session(session, u)
