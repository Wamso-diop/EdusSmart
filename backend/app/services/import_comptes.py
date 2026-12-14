"""Import Excel des comptes par la scolarité (SPEC F1, décision de Boris du 14/12/2026).

Une ligne par personne : matricule, nom, prénom, e-mail (facultatif), rôle(s) séparés par des
virgules. Le matricule est obligatoire pour un étudiant ; le personnel sans matricule se connecte
avec son e-mail. Tout ou rien : si une ligne a une anomalie, aucun compte n'est créé.
"""

import io
import unicodedata
import zipfile
from dataclasses import dataclass, field

from email_validator import EmailNotValidError, validate_email
from openpyxl import Workbook, load_workbook
from sqlmodel import Session, col, select

from app.core import security
from app.models import ROLES, Role, Utilisateur
from app.services.audit import journaliser
from app.services.mots_de_passe import mot_de_passe_provisoire

TAILLE_MAX = 2 * 1024 * 1024  # 2 Mo
# Un .xlsx est un zip : borne la taille décompressée (bombe zip) et les lignes parcourues.
DECOMPRESSE_MAX = 40 * 1024 * 1024
LIGNES_PARCOURUES_MAX = 20_000
# Une promotion par fichier : chaque compte coûte un hachage argon2 (~80 ms), 500 comptes ≈ 40 s.
LIGNES_MAX = 500
# Comptes que la scolarité gère seule ; ceux du personnel relèvent de l'administrateur (un compte
# d'enseignant ou de scolarité repris par réinitialisation donnerait ses droits : audit, M3).
ROLES_SCOLARITE = frozenset({"etudiant", "delegue"})


def peut_gerer(roles_acteur: list[str], roles_cible: list[str]) -> bool:
    return "admin" in roles_acteur or (
        "scolarite" in roles_acteur and set(roles_cible) <= ROLES_SCOLARITE
    )


COLONNES = {  # en-tête normalisé -> champ
    "matricule": "matricule",
    "nom": "nom",
    "prenom": "prenom",
    "email": "email",
    "e-mail": "email",
    "mail": "email",
    "role": "roles",
    "roles": "roles",
    "role(s)": "roles",
}
_DEBUTS_INTERDITS = ("=", "+", "-", "@")  # formules Excel : refusées pour protéger la fiche


class FichierInvalide(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass
class Ligne:
    numero: int  # numéro de ligne dans Excel
    matricule: str | None
    nom: str
    prenom: str
    email: str | None
    roles: list[str]
    erreurs: list[str] = field(default_factory=list)


@dataclass
class Creation:
    ligne: Ligne
    mot_de_passe: str  # provisoire, remis une seule fois dans la fiche


def _norme(texte: object) -> str:
    t = unicodedata.normalize("NFKD", str(texte).strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _texte(valeur: object) -> str:
    if valeur is None:
        return ""
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)  # matricule saisi comme nombre dans Excel
    return " ".join(str(valeur).split())


def lire(contenu: bytes) -> list[Ligne]:
    if len(contenu) > TAILLE_MAX:
        raise FichierInvalide("Le fichier dépasse 2 Mo.")
    if not contenu.startswith(b"PK\x03\x04"):
        raise FichierInvalide("Le fichier doit être un classeur Excel (.xlsx).")
    try:
        with zipfile.ZipFile(io.BytesIO(contenu)) as archive:
            decompresse = sum(info.file_size for info in archive.infolist())
    except zipfile.BadZipFile:
        raise FichierInvalide("Le classeur Excel est illisible.") from None
    if decompresse > DECOMPRESSE_MAX:
        raise FichierInvalide("Le classeur est trop volumineux une fois décompressé.")
    try:
        classeur = load_workbook(io.BytesIO(contenu), read_only=True, data_only=True)
    except Exception:
        raise FichierInvalide("Le classeur Excel est illisible.") from None
    feuille = classeur.worksheets[0]
    lignes_brutes = feuille.iter_rows(values_only=True, max_col=50)  # colonnes bornées
    entete = next(lignes_brutes, None)
    if not entete:
        raise FichierInvalide("Le classeur est vide.")
    index = {COLONNES[_norme(v)]: i for i, v in enumerate(entete) if v and _norme(v) in COLONNES}
    manquantes = [c for c in ("matricule", "nom", "prenom", "roles") if c not in index]
    if manquantes:
        raise FichierInvalide(
            "Colonnes manquantes : "
            + ", ".join(manquantes)
            + ". Attendu : matricule, nom, prénom, e-mail (facultatif), rôles."
        )

    lignes: list[Ligne] = []
    for numero, valeurs in enumerate(lignes_brutes, start=2):
        if numero > LIGNES_PARCOURUES_MAX:
            raise FichierInvalide(f"Au plus {LIGNES_PARCOURUES_MAX} lignes dans la feuille.")

        def cellule(champ: str, v=valeurs) -> str:
            i = index.get(champ)
            return _texte(v[i]) if i is not None and i < len(v) else ""

        if not any(_texte(v) for v in valeurs):
            continue  # ligne vide
        if len(lignes) >= LIGNES_MAX:
            raise FichierInvalide(f"Au plus {LIGNES_MAX} comptes par fichier.")
        roles = [_norme(r) for r in cellule("roles").replace(";", ",").split(",") if r.strip()]
        lignes.append(
            Ligne(
                numero=numero,
                matricule=cellule("matricule").upper() or None,
                nom=cellule("nom"),
                prenom=cellule("prenom"),
                email=cellule("email").lower() or None,
                roles=roles,
            )
        )
    if not lignes:
        raise FichierInvalide("Aucun compte dans le fichier.")
    return lignes


def analyser(session: Session, lignes: list[Ligne], roles_acteur: list[str]) -> bool:
    """Remplit ligne.erreurs. True si toutes les lignes sont valides."""
    vus_matricules: dict[str, int] = {}
    vus_emails: dict[str, int] = {}
    matricules = [li.matricule for li in lignes if li.matricule]
    emails = [li.email for li in lignes if li.email]
    deja_m = set(
        session.exec(
            select(Utilisateur.matricule).where(col(Utilisateur.matricule).in_(matricules))
        ).all()
    )
    deja_e = set(
        session.exec(select(Utilisateur.email).where(col(Utilisateur.email).in_(emails))).all()
    )

    for li in lignes:
        e = li.erreurs
        if not li.matricule and {"etudiant", "delegue"} & set(li.roles):
            e.append("Matricule manquant (obligatoire pour un étudiant).")
        elif not li.matricule and not li.email:
            e.append("Matricule ou e-mail requis pour se connecter.")
        elif li.matricule and len(li.matricule) > 32:
            e.append("Matricule trop long (32 caractères au plus).")
        if not li.nom:
            e.append("Nom manquant.")
        if len(li.nom) > 100 or len(li.prenom) > 100:
            e.append("Nom ou prénom trop long (100 caractères au plus).")
        valeurs = (li.matricule or "", li.nom, li.prenom, li.email or "")
        if any(v.startswith(_DEBUTS_INTERDITS) for v in valeurs):
            e.append("Une cellule commence par = + - ou @ : refusée (formule Excel).")
        if li.email:
            try:
                validate_email(li.email, check_deliverability=False)
            except EmailNotValidError:
                e.append("Adresse e-mail invalide.")
        if not li.roles:
            e.append("Rôle manquant.")
        inconnus = [r for r in li.roles if r not in ROLES]
        if inconnus:
            e.append(f"Rôle inconnu : {', '.join(inconnus)}. Rôles possibles : {', '.join(ROLES)}.")
        if li.roles and not inconnus and not peut_gerer(roles_acteur, li.roles):
            e.append(
                "Seul un administrateur peut créer un compte du personnel "
                "(enseignant, responsable, scolarité, administrateur)."
            )
        if li.matricule:
            if li.matricule in deja_m:
                e.append("Ce matricule a déjà un compte.")
            elif li.matricule in vus_matricules:
                e.append(f"Matricule en double (déjà ligne {vus_matricules[li.matricule]}).")
            vus_matricules.setdefault(li.matricule, li.numero)
        if li.email:
            if li.email in deja_e:
                e.append("Cette adresse e-mail a déjà un compte.")
            elif li.email in vus_emails:
                e.append(f"E-mail en double (déjà ligne {vus_emails[li.email]}).")
            vus_emails.setdefault(li.email, li.numero)
    return all(not li.erreurs for li in lignes)


def creer(session: Session, lignes: list[Ligne], acteur_id: int) -> list[Creation]:
    """Crée tous les comptes dans une seule transaction (à n'appeler que si analyser() est vrai)."""
    roles = {r.code: r for r in session.exec(select(Role)).all()}
    creations = []
    for li in lignes:
        mdp = mot_de_passe_provisoire()
        u = Utilisateur(
            matricule=li.matricule,
            email=li.email,
            nom=li.nom,
            prenom=li.prenom,
            mot_de_passe_hash=security.hacher(mdp),
            doit_changer_mdp=True,
            roles=[roles[c] for c in dict.fromkeys(li.roles)],
        )
        session.add(u)
        session.flush()
        journaliser(
            session,
            acteur_id,
            "compte.cree",
            "utilisateur",
            u.id,
            apres={
                "matricule": u.matricule,
                "nom": u.nom,
                "prenom": u.prenom,
                "email": u.email,
                "roles": sorted(set(li.roles)),
            },
        )
        creations.append(Creation(li, mdp))
    session.commit()
    return creations


def fiche(creations: list[Creation]) -> bytes:
    """Classeur à remettre aux intéressés : identifiant et mot de passe provisoire."""
    classeur = Workbook()
    f = classeur.active
    f.title = "Comptes créés"
    f.append(["Matricule", "Nom", "Prénom", "E-mail", "Mot de passe provisoire"])
    for c in creations:
        li = c.ligne
        f.append([li.matricule, li.nom, li.prenom, li.email or "", c.mot_de_passe])
    for ligne in f.iter_rows():
        for cellule in ligne:
            cellule.data_type = "s"  # jamais une formule, même si une valeur commence par =
    for lettre, largeur in zip("ABCDE", (16, 24, 24, 32, 26), strict=True):
        f.column_dimensions[lettre].width = largeur
    sortie = io.BytesIO()
    classeur.save(sortie)
    return sortie.getvalue()
