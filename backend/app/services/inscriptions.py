"""Inscription libre des étudiants et validation par le responsable de filière (SPEC F1).

Le compte créé est « en attente » : il permet de se connecter mais n'ouvre aucune route métier
(deps.utilisateur_courant). Seul un responsable de la filière choisie (table responsable_filiere),
ou l'administrateur, valide ou refuse.
"""

from sqlmodel import Session, col, select

from app.core import horloge, security
from app.models import Filiere, ResponsableFiliere, Role, Utilisateur
from app.services.audit import journaliser
from app.services.auth import ErreurAuth, normaliser
from app.services.mots_de_passe import erreurs_mot_de_passe

_DEBUTS_INTERDITS = ("=", "+", "-", "@")  # formules de tableur (exports Excel des listes)


class InscriptionInvalide(ErreurAuth):
    code = "inscription_invalide"

    def __init__(self, raisons: list[str]):
        super().__init__(" ".join(raisons))
        self.raisons = raisons


class DemandeIntrouvable(ErreurAuth):
    code = "demande_introuvable"

    def __init__(self):
        super().__init__("Cette demande n'existe pas ou ne relève pas de vos filières.")


class DemandeDejaTraitee(ErreurAuth):
    code = "demande_deja_traitee"

    def __init__(self):
        super().__init__("Cette demande a déjà été traitée.")


def inscrire(
    session: Session,
    matricule: str,
    nom: str,
    prenom: str,
    email: str,
    filiere_id: int,
    niveau: int,
    mot_de_passe: str,
) -> Utilisateur:
    matricule, email = normaliser(matricule), normaliser(email)
    nom, prenom = " ".join(nom.split()), " ".join(prenom.split())
    raisons = []
    if "@" in matricule or not matricule:
        raisons.append("Matricule invalide.")
    if any(v.startswith(_DEBUTS_INTERDITS) for v in (matricule, nom, prenom, email)):
        raisons.append("Les champs ne peuvent pas commencer par = + - ou @.")
    filiere = session.get(Filiere, filiere_id)
    if filiere is None:
        raisons.append("Choisissez votre filière dans la liste.")
    elif not filiere.niveau_min <= niveau <= filiere.niveau_max:
        # Niveaux 1 et 2 : tronc commun ; niveaux 3 à 5 : filière de spécialité.
        lien = "et" if filiere.niveau_max - filiere.niveau_min == 1 else "à"
        raisons.append(
            f"{filiere.nom} : niveaux {filiere.niveau_min} {lien} {filiere.niveau_max} seulement."
        )
    if session.exec(select(Utilisateur.id).where(Utilisateur.matricule == matricule)).first():
        raisons.append(
            "Ce matricule a déjà un compte. Connectez-vous ou adressez-vous à la scolarité."
        )
    if session.exec(select(Utilisateur.id).where(Utilisateur.email == email)).first():
        raisons.append("Cette adresse e-mail a déjà un compte.")
    raisons += erreurs_mot_de_passe(mot_de_passe, matricule, email)
    if raisons:
        raise InscriptionInvalide(raisons)

    etudiant = session.exec(select(Role).where(Role.code == "etudiant")).one()
    u = Utilisateur(
        matricule=matricule,
        email=email,
        nom=nom,
        prenom=prenom,
        mot_de_passe_hash=security.hacher(mot_de_passe),
        doit_changer_mdp=False,
        inscription_statut="en_attente",
        filiere_id=filiere_id,
        niveau=niveau,
        roles=[etudiant],
    )
    session.add(u)
    session.flush()
    journaliser(
        session,
        u.id,
        "compte.inscription",
        "utilisateur",
        u.id,
        apres={
            "matricule": matricule,
            "nom": nom,
            "prenom": prenom,
            "email": email,
            "filiere_id": filiere_id,
            "niveau": niveau,
        },
    )
    session.commit()
    session.refresh(u)
    return u


def filieres_gerees(session: Session, acteur: Utilisateur) -> set[int] | None:
    """Filières dont l'acteur traite les inscriptions ; None = toutes (administrateur)."""
    if "admin" in acteur.codes_roles:
        return None
    return set(
        session.exec(
            select(ResponsableFiliere.filiere_id).where(
                ResponsableFiliere.utilisateur_id == acteur.id
            )
        ).all()
    )


def demandes(
    session: Session, acteur: Utilisateur, statut: str = "en_attente"
) -> list[tuple[Utilisateur, Filiere | None]]:
    requete = (
        select(Utilisateur, Filiere)
        .join(Filiere, col(Utilisateur.filiere_id) == Filiere.id, isouter=True)
        .where(Utilisateur.inscription_statut == statut)
        .order_by(col(Utilisateur.cree_le))
    )
    perimetre = filieres_gerees(session, acteur)
    if perimetre is not None:
        if not perimetre:
            return []
        requete = requete.where(col(Utilisateur.filiere_id).in_(perimetre))
    return list(session.exec(requete).all())


def decider(
    session: Session, acteur: Utilisateur, utilisateur_id: int, valider: bool, motif: str | None
) -> Utilisateur:
    cible = session.get(Utilisateur, utilisateur_id)
    perimetre = filieres_gerees(session, acteur)
    # Hors périmètre ou compte du personnel : même réponse qu'une demande inexistante.
    if (
        cible is None
        or cible.inscription_statut is None
        or (perimetre is not None and cible.filiere_id not in perimetre)
    ):
        raise DemandeIntrouvable()
    if cible.inscription_statut != "en_attente":
        raise DemandeDejaTraitee()
    cible.inscription_statut = "valide" if valider else "refuse"
    cible.motif_refus = None if valider else (motif or "").strip()
    cible.inscription_decidee_par = acteur.id
    cible.inscription_decidee_le = horloge.maintenant()
    journaliser(
        session,
        acteur.id,
        "inscription.validee" if valider else "inscription.refusee",
        "utilisateur",
        cible.id,
        avant={"statut": "en_attente"},
        apres={"statut": cible.inscription_statut, "motif": cible.motif_refus},
    )
    session.add(cible)
    session.commit()
    session.refresh(cible)
    return cible
