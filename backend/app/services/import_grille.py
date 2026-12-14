"""Import Excel de la grille des enseignements (SPEC F2).

Une ligne par EC : département, filière, niveau, semestre, centre d'intérêt, code UE, intitulé UE,
crédits UE, code EC, intitulé EC, CM, TD, TP, TPE, TH, crédits EC.

Trois temps : lire le fichier, analyser (anomalies ligne par ligne, corrigées à l'écran puis
réanalysées), publier tout ou rien. Rien n'est corrigé automatiquement (CLAUDE.md, règle 12).
Mutualisation : un code d'EC présent dans plusieurs filières ne crée qu'un seul EC.
"""

import re
from collections import defaultdict
from typing import Annotated

from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from app.models import EC, UE, UEEC, Departement, Filiere, Utilisateur
from app.services import classeur
from app.services.audit import journaliser
from app.services.classeur import FichierInvalide

LIGNES_MAX = 3000  # toute l'école tient en ~1 500 lignes
TOLERANCE = 0.01
CREDITS_SEMESTRE_MAX = 30  # règle de l'école (décision de Boris, 14/12/2026)
TEXTE_MAX = 200

COLONNES = {  # en-tête normalisé -> champ
    "departement": "departement",
    "filiere": "filiere",
    "niveau": "niveau",
    "semestre": "semestre",
    "centre d'interet": "centre_interet",
    "centre d interet": "centre_interet",
    "code ue": "code_ue",
    "intitule ue": "intitule_ue",
    "credits ue": "credits_ue",
    "code ec": "code_ec",
    "intitule ec": "intitule_ec",
    "cm": "cm",
    "td": "td",
    "tp": "tp",
    "tpe": "tpe",
    "th": "th",
    "credits ec": "credits_ec",
}
OBLIGATOIRES = ("filiere", "semestre", "code_ue", "intitule_ue", "code_ec", "intitule_ec")
HEURES = ("cm", "td", "tp", "tpe")
NOMBRES = ("niveau", "semestre", "credits_ue", "cm", "td", "tp", "tpe", "th", "credits_ec")
# Lettres majuscules, un tiret facultatif, des chiffres : EPD-GIT-3012, EPD-TCO401, EPD-GM3021.
LIBELLES = {
    "filiere": "Filière", "niveau": "Niveau", "semestre": "Semestre", "code_ue": "Code UE",
    "intitule_ue": "Intitulé UE", "credits_ue": "Crédits UE", "code_ec": "Code EC",
    "intitule_ec": "Intitulé EC", "cm": "CM", "td": "TD", "tp": "TP", "tpe": "TPE", "th": "TH",
    "credits_ec": "Crédits EC",
}  # fmt: skip
CODE = re.compile(r"^[A-Z]{2,5}(-[A-Z]{2,5})?-?\d{3,5}$")


Texte = Annotated[str, Field(max_length=TEXTE_MAX)]
Nombre = Annotated[float | None, Field(ge=0, le=10_000)]


class LigneGrille(BaseModel):
    """Une ligne de la grille ; sert aussi de schéma d'API (lignes corrigées à l'écran)."""

    numero: int = Field(ge=1, le=100_000)
    departement: Texte = ""
    filiere: Texte = ""
    niveau: Nombre = None
    semestre: Nombre = None
    centre_interet: Texte = ""
    code_ue: Texte = ""
    intitule_ue: Texte = ""
    credits_ue: Nombre = None
    code_ec: Texte = ""
    intitule_ec: Texte = ""
    cm: Nombre = None
    td: Nombre = None
    tp: Nombre = None
    tpe: Nombre = None
    th: Nombre = None
    credits_ec: Nombre = None
    # Remplis par l'analyse ; ignorés en entrée.
    filiere_id: int | None = None
    erreurs: list[str] = []


def _nombre(valeur: object) -> float | None | str:
    """Nombre, None si vide, ou le texte d'origine s'il n'est pas lisible (devient une anomalie)."""
    t = classeur.texte(valeur)
    if not t:
        return None
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return t


def lire(contenu: bytes) -> list[LigneGrille]:
    brutes = classeur.lignes(contenu)
    _, entete = next(brutes, (1, None))
    if not entete:
        raise FichierInvalide("Le classeur est vide.")
    index = {
        COLONNES[classeur.norme(v)]: i
        for i, v in enumerate(entete)
        if v and classeur.norme(v) in COLONNES
    }
    manquantes = [
        c for c in (*OBLIGATOIRES, *HEURES, "th", "credits_ue", "credits_ec") if c not in index
    ]
    if manquantes:
        raise FichierInvalide("Colonnes manquantes : " + ", ".join(manquantes) + ".")
    lignes: list[LigneGrille] = []
    for numero, valeurs in brutes:
        if not any(classeur.texte(v) for v in valeurs):
            continue
        if len(lignes) >= LIGNES_MAX:
            raise FichierInvalide(f"Au plus {LIGNES_MAX} lignes par fichier.")
        ligne = LigneGrille(numero=numero)
        for champ, i in index.items():
            v = valeurs[i] if i < len(valeurs) else None
            if champ in NOMBRES:
                n = _nombre(v)
                if isinstance(n, str):
                    ligne.erreurs.append(f"{LIBELLES[champ]} : « {n} » n'est pas un nombre.")
                    n = None
                setattr(ligne, champ, n)
            else:
                setattr(ligne, champ, classeur.texte(v))
        lignes.append(ligne)
    return lignes


def _filieres(session: Session) -> dict[str, list[Filiere]]:
    """Filières connues par sigle et par nom normalisés."""
    par_cle: dict[str, list[Filiere]] = defaultdict(list)
    for f in session.exec(select(Filiere)).all():
        for cle in {classeur.norme(f.nom), classeur.norme(f.sigle or "")} - {""}:
            par_cle[cle].append(f)
    return par_cle


def _prefixe(code: str) -> str:
    return re.sub(r"-?\d+$", "", code)


def analyser(session: Session, lignes: list[LigneGrille]) -> list[LigneGrille]:
    """Ajoute à chaque ligne ses anomalies. Publiable seulement si aucune ligne n'en a."""
    filieres = _filieres(session)
    sigles_dep = {
        classeur.norme(d.sigle or ""): d.id for d in session.exec(select(Departement)).all()
    }
    prefixes = {
        _prefixe(x) for ligne in lignes for x in (ligne.code_ue, ligne.code_ec) if CODE.match(x)
    }

    for ligne in lignes:
        e = ligne.erreurs
        for champ, libelle in LIBELLES.items():
            v = getattr(ligne, champ)
            if isinstance(v, str) and len(v) > TEXTE_MAX:
                e.append(f"{libelle} : plus de {TEXTE_MAX} caractères.")
            elif isinstance(v, float) and v < 0:
                e.append(f"{libelle} : valeur négative.")
        for champ in OBLIGATOIRES:
            if getattr(ligne, champ) in ("", None):
                e.append(f"{LIBELLES[champ]} manquant.")
        for texte in (ligne.intitule_ue, ligne.intitule_ec, ligne.centre_interet):
            if texte.startswith(classeur.DEBUTS_INTERDITS):
                e.append(f"« {texte[:30]} » commence par un signe de formule Excel.")

        # Filière : par sigle ou par nom ; le département départage les homonymes.
        candidates = filieres.get(classeur.norme(ligne.filiere), []) if ligne.filiere else []
        dep = sigles_dep.get(classeur.norme(ligne.departement))
        if len(candidates) > 1 and dep:
            candidates = [f for f in candidates if f.departement_id == dep]
        f = candidates[0] if len(candidates) == 1 else None
        ligne.filiere_id = f.id if f else None
        if ligne.filiere and not candidates:
            e.append(f"Filière « {ligne.filiere} » inconnue.")
        elif len(candidates) > 1:
            e.append(f"Filière « {ligne.filiere} » ambiguë : précisez le département.")

        if ligne.semestre is not None:
            s = ligne.semestre
            if not s.is_integer() or not 1 <= s <= 10:
                e.append(f"Semestre {s:g} invalide (1 à 10).")
            elif f and not 2 * f.niveau_min - 1 <= s <= 2 * f.niveau_max:
                e.append(
                    f"Semestre {s:g} hors des niveaux de {f.nom} ({f.niveau_min} à {f.niveau_max})."
                )
            elif ligne.niveau is not None and ligne.niveau != (s + 1) // 2:
                e.append(f"Niveau {ligne.niveau:g} incohérent avec le semestre {s:g}.")

        for nom, code in (("UE", ligne.code_ue), ("EC", ligne.code_ec)):
            if not code:
                continue
            if (m := re.match(r"^([A-Z-]*[A-Z])0", code)) and f"{m[1]}O" in prefixes:
                # EPD-TC0-401 : zéro tapé à la place du O, alors qu'EPD-TCO existe dans la grille.
                e.append(f"Code {nom} « {code} » : zéro à la place de la lettre O ?")
            elif not CODE.match(code):
                e.append(f"Code {nom} « {code} » mal formé (espace, minuscule ou tiret en trop).")

        if ligne.th is None:
            e.append("TH manquant.")
        elif all(getattr(ligne, h) is not None for h in HEURES):
            somme = sum(getattr(ligne, h) for h in HEURES)
            if abs(somme - ligne.th) > TOLERANCE:
                e.append(f"TH {ligne.th:g} différent de CM+TD+TP+TPE ({somme:g}).")
        if ligne.credits_ec is None:
            e.append("Crédits de l'EC manquants.")
        if ligne.credits_ue is None:
            e.append("Crédits de l'UE manquants.")

    _coherence(session, lignes)
    return lignes


def _signature_ec(ligne: LigneGrille) -> tuple:
    return (
        classeur.norme(ligne.intitule_ec),
        ligne.cm,
        ligne.td,
        ligne.tp,
        ligne.tpe,
        ligne.th,
        ligne.credits_ec,
    )


def _coherence(session: Session, lignes: list[LigneGrille]) -> None:
    """Règles entre lignes : doublons, mutualisation, crédits d'UE et de semestre, déjà publié."""
    par_ue: dict[tuple, list[LigneGrille]] = defaultdict(list)
    par_ec: dict[str, list[LigneGrille]] = defaultdict(list)
    for ligne in lignes:
        if ligne.code_ue:
            par_ue[(ligne.filiere_id, ligne.code_ue)].append(ligne)
        if ligne.code_ec:
            par_ec[ligne.code_ec].append(ligne)
    codes_ue = {ligne.code_ue for ligne in lignes}

    par_semestre: dict[tuple, list[LigneGrille]] = defaultdict(list)
    for ligne in lignes:
        if ligne.filiere_id and ligne.semestre is not None:
            par_semestre[(ligne.filiere_id, ligne.semestre)].append(ligne)
    for (_, semestre), groupe in par_semestre.items():
        total = sum(x.credits_ec or 0 for x in groupe)
        if total > CREDITS_SEMESTRE_MAX + TOLERANCE:
            groupe[0].erreurs.append(
                f"Semestre {semestre:g} de {groupe[0].filiere} : {total:g} crédits, "
                f"{CREDITS_SEMESTRE_MAX} au plus."
            )

    for (filiere_id, code), groupe in par_ue.items():
        premiere = groupe[0]
        variantes = {(classeur.norme(x.intitule_ue), x.semestre, x.credits_ue) for x in groupe}
        if len(variantes) > 1:
            for x in groupe:
                x.erreurs.append(f"Code UE {code} utilisé pour plusieurs UE dans la même filière.")
            continue
        credits = [x.credits_ec for x in groupe]
        total = sum(c for c in credits if c is not None)
        if (
            premiere.credits_ue is not None
            and None not in credits
            and abs(total - premiere.credits_ue) > TOLERANCE
        ):
            premiere.erreurs.append(
                f"UE {code} : {premiere.credits_ue:g} crédits, ses EC en totalisent {total:g}."
            )
        if (
            filiere_id
            and session.exec(
                select(UE.id).where(UE.filiere_id == filiere_id, UE.code == code)
            ).first()
        ):
            premiere.erreurs.append(f"UE {code} déjà publiée pour cette filière.")

    existants = {
        ec.code: ec for ec in session.exec(select(EC).where(col(EC.code).in_(list(par_ec)))).all()
    }
    for code, groupe in par_ec.items():
        vus = {(x.filiere_id, x.code_ue) for x in groupe}
        if len(vus) < len(groupe):
            for x in groupe:
                x.erreurs.append(f"EC {code} présent deux fois dans la même UE.")
        if len({_signature_ec(x) for x in groupe}) > 1:
            # Même code, intitulé ou volumes différents : deux EC distincts, pas une mutualisation.
            for x in groupe:
                x.erreurs.append(f"Code EC {code} utilisé pour des EC différents.")
        if code in codes_ue:
            for x in groupe:
                x.erreurs.append(f"Code EC {code} identique à un code d'UE.")
        ec = existants.get(code)
        if ec and classeur.norme(ec.intitule) != classeur.norme(groupe[0].intitule_ec):
            for x in groupe:
                x.erreurs.append(f"EC {code} existe déjà sous l'intitulé « {ec.intitule} ».")


def publier(session: Session, acteur: Utilisateur, lignes: list[LigneGrille]) -> dict[str, int]:
    """Tout ou rien : réanalyse, puis crée UE, EC (réutilisés si déjà connus) et liens."""
    if any(ligne.erreurs for ligne in analyser(session, lignes)):
        raise FichierInvalide("La grille contient encore des anomalies : rien n'a été publié.")
    ues: dict[tuple, UE] = {}
    ecs = {
        ec.code: ec
        for ec in session.exec(
            select(EC).where(col(EC.code).in_([x.code_ec for x in lignes]))
        ).all()
    }
    nouveaux_ec = 0
    for x in lignes:
        cle = (x.filiere_id, x.code_ue)
        if cle not in ues:
            ues[cle] = UE(
                filiere_id=x.filiere_id,
                semestre=int(x.semestre),
                code=x.code_ue,
                intitule=x.intitule_ue,
                credits=x.credits_ue,
                centre_interet=x.centre_interet or None,
            )
            session.add(ues[cle])
        if x.code_ec not in ecs:
            ecs[x.code_ec] = EC(
                code=x.code_ec,
                intitule=x.intitule_ec,
                **{h: getattr(x, h) or 0 for h in (*HEURES, "th")},
                credits=x.credits_ec,
            )
            session.add(ecs[x.code_ec])
            nouveaux_ec += 1
    session.flush()
    for x in lignes:
        session.add(UEEC(ue_id=ues[(x.filiere_id, x.code_ue)].id, ec_id=ecs[x.code_ec].id))
    bilan = {"ue": len(ues), "ec": nouveaux_ec, "liens": len(lignes)}
    journaliser(session, acteur.id, "publier", "grille", None, apres=bilan)
    session.commit()
    return bilan
