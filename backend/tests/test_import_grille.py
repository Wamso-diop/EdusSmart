import io

import pytest
from openpyxl import Workbook
from sqlmodel import Session, func, select

from app.core import db
from app.models import EC, UE, UEEC, AuditLog
from app.services import import_grille
from app.services.classeur import FichierInvalide

ENTETE = [
    "Département", "Filière", "Niveau", "Semestre", "Centre d'intérêt", "Code UE", "Intitulé UE",
    "Crédits UE", "Code EC", "Intitulé EC", "CM", "TD", "TP", "TPE", "TH", "Crédits EC",
]  # fmt: skip


def ligne(filiere="GL", semestre=5, code_ue="EPD-GIT-301", intitule_ue="Programmation",
          credits_ue=6, code_ec="EPD-GIT-3011", intitule_ec="Algorithmique",
          cm=20, td=10, tp=10, tpe=5, th=45, credits_ec=3, departement="GIT"):  # fmt: skip
    niveau = (semestre + 1) // 2 if isinstance(semestre, int) else None
    return [departement, filiere, niveau, semestre, "Informatique", code_ue, intitule_ue,
            credits_ue, code_ec, intitule_ec, cm, td, tp, tpe, th, credits_ec]  # fmt: skip


def classeur(lignes, entete=ENTETE) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(entete)
    for x in lignes:
        ws.append(x)
    sortie = io.BytesIO()
    wb.save(sortie)
    return sortie.getvalue()


def analyse(lignes):
    with Session(db.engine) as s:
        return import_grille.analyser(s, import_grille.lire(classeur(lignes)))


def erreurs(lignes) -> list[str]:
    return [e for x in analyse(lignes) for e in x.erreurs]


GRILLE_VALIDE = [
    ligne(),
    ligne(code_ec="EPD-GIT-3012", intitule_ec="Structures de données"),
    # Même EC, même intitulé et volumes, dans RT : mutualisation.
    ligne(filiere="RT", code_ue="EPD-GIT-311", intitule_ue="Informatique", credits_ue=3),
]


def test_grille_valide_publiee_avec_mutualisation(base, compte):
    admin = compte(["admin"])
    assert erreurs(GRILLE_VALIDE) == []
    with Session(db.engine) as s:
        bilan = import_grille.publier(s, admin, import_grille.lire(classeur(GRILLE_VALIDE)))
        assert bilan == {"ue": 2, "ec": 2, "liens": 3}
        algo = s.exec(select(EC).where(EC.code == "EPD-GIT-3011")).one()
        assert (
            s.exec(select(func.count()).select_from(UEEC).where(UEEC.ec_id == algo.id)).one() == 2
        )
        assert s.exec(select(func.count()).select_from(EC)).one() == 2  # un seul EC partagé
        assert s.exec(select(AuditLog).where(AuditLog.objet_type == "grille")).one()


@pytest.mark.parametrize(
    ("modif", "attendu"),
    [
        ({"code_ue": "EPD-GIT 309"}, "mal formé"),
        ({"code_ec": "epd-git-3011"}, "mal formé"),
        ({"code_ec": "EPD-QSE--332"}, "mal formé"),
        ({"th": 50}, "TH 50 ≠ CM+TD+TP+TPE (45)"),
        ({"th": None}, "TH manquant"),
        ({"credits_ec": None}, "Crédits de l'EC manquants"),
        ({"filiere": "Inconnue"}, "Filière « Inconnue » inconnue"),
        ({"semestre": 2}, "hors des niveaux"),
        ({"semestre": 11}, "Semestre 11 invalide"),
        ({"intitule_ec": "@commande"}, "signe de formule"),
        ({"cm": "vingt"}, "n'est pas un nombre"),
        ({"intitule_ec": ""}, "Intitulé EC manquant"),
        ({"credits_ue": None}, "Crédits de l'UE manquants"),
        ({"code_ue": ""}, "Code UE manquant"),
    ],
)
def test_anomalies_d_une_ligne(base, modif, attendu):
    lignes = [ligne(**modif), ligne(code_ec="EPD-GIT-3012", intitule_ec="Structures")]
    assert any(attendu in e for e in erreurs(lignes)), erreurs(lignes)


def test_credits_d_ue_incoherents(base):
    assert "UE EPD-GIT-301 : 6 crédits, ses EC en totalisent 3." in erreurs([ligne()])


def test_meme_code_pour_deux_ec_differents(base):
    lignes = [ligne(), ligne(code_ue="EPD-GIT-302", intitule_ue="Réseaux", intitule_ec="Autre")]
    assert any("utilisé pour des EC différents" in e for e in erreurs(lignes))


def test_meme_code_pour_deux_ue_differentes(base):
    lignes = [ligne(credits_ue=3), ligne(intitule_ue="Autre UE", code_ec="EPD-GIT-3012")]
    assert any("plusieurs UE dans la même filière" in e for e in erreurs(lignes))


def test_zero_a_la_place_de_o(base):
    lignes = [
        ligne(code_ue="EPD-TCO-401", code_ec="EPD-TCO-4011", credits_ue=3),
        ligne(
            code_ue="EPD-TC0402",
            code_ec="EPD-TC04021",
            intitule_ue="Anglais",
            intitule_ec="Anglais",
            credits_ue=3,
        ),  # fmt: skip
    ]
    assert "Code UE « EPD-TC0402 » : zéro à la place de la lettre O ?" in erreurs(lignes)


def test_code_ec_identique_a_un_code_d_ue(base):
    lignes = [ligne(code_ue="EPD-GIT-515", code_ec="EPD-GIT-515", semestre=9, filiere="RT")]
    assert any("identique à un code d'UE" in e for e in erreurs(lignes))


def test_credits_decimaux_et_virgule(base):
    lignes = [ligne(credits_ue="2,5", credits_ec="2,5", cm="17,5", td=10, tp=5, tpe=5, th="37,5")]
    (x,) = analyse(lignes)
    assert (x.credits_ec, x.th, x.erreurs) == (2.5, 37.5, [])


def test_publication_refusee_si_anomalie(base, compte):
    admin = compte(["admin"])
    with Session(db.engine) as s:
        with pytest.raises(FichierInvalide):
            import_grille.publier(s, admin, import_grille.lire(classeur([ligne(th=99)])))
        assert s.exec(select(func.count()).select_from(UE)).one() == 0


def test_deuxieme_publication_signalee(base, compte):
    admin = compte(["admin"])
    with Session(db.engine) as s:
        import_grille.publier(s, admin, import_grille.lire(classeur(GRILLE_VALIDE)))
    assert any("déjà publiée" in e for e in erreurs(GRILLE_VALIDE))
    autre = [ligne(code_ue="EPD-GIT-401", semestre=7, intitule_ec="Autre intitulé", credits_ue=3)]
    assert any("existe déjà sous l'intitulé « Algorithmique »" in e for e in erreurs(autre))


def test_colonnes_manquantes(base):
    with pytest.raises(FichierInvalide, match="Colonnes manquantes : th"):
        import_grille.lire(classeur([], entete=[c for c in ENTETE if c != "TH"]))


def test_lignes_vides_ignorees(base):
    assert len(import_grille.lire(classeur([ligne(), [None] * 16, ligne()]))) == 2


def test_niveau_incoherent_avec_le_semestre(base):
    x = ligne(credits_ue=3)
    x[2] = 4  # niveau 4 pour le semestre 5
    assert "Niveau 4 incohérent avec le semestre 5." in erreurs([x])


def test_ec_deux_fois_dans_la_meme_ue(base):
    assert any("présent deux fois dans la même UE" in e for e in erreurs([ligne(), ligne()]))


def test_classeur_vide(base):
    wb = Workbook()
    sortie = io.BytesIO()
    wb.save(sortie)
    with pytest.raises(FichierInvalide, match="vide"):
        import_grille.lire(sortie.getvalue())
