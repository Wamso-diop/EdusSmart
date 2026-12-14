from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog, ChefDepartement, Departement, Filiere, SeanceClasse, Utilisateur
from app.services import import_grille, seances
from app.services.seances import ErreurSeance
from tests.test_import_grille import GRILLE_VALIDE, classeur

DOUALA = ZoneInfo("Africa/Douala")


def h(jour: int, heure: int, minute: int = 0) -> datetime:
    """Janvier 2027, heure de Douala."""
    return datetime(2027, 1, jour, heure, minute, tzinfo=DOUALA)


def filiere(sigle: str) -> int:
    with Session(db.engine) as s:
        return s.exec(select(Filiere.id).where(Filiere.sigle == sigle)).one()


@pytest.fixture
def monde(base, compte):
    """Grille GL/RT publiée (EPD-GIT-3011 mutualisé), un chef du GIT, deux enseignants."""
    admin = compte(["admin"], matricule="ADM")
    with Session(db.engine) as s:
        import_grille.publier(s, admin, import_grille.lire(classeur(GRILLE_VALIDE)))
        ec = s.exec(select(import_grille.EC).where(import_grille.EC.code == "EPD-GIT-3011")).one()
        git = s.exec(select(Departement).where(Departement.sigle == "GIT")).one()
        chef = compte(["chef_departement"], matricule="CHEF")
        s.add(ChefDepartement(utilisateur_id=chef.id, departement_id=git.id))
        s.commit()
        return {
            "admin": admin,
            "chef": chef,
            "ec": ec.id,
            "ens": compte(["enseignant"], matricule="ENS1", nom="Mbarga", prenom="Jean"),
            "ens2": compte(["enseignant"], matricule="ENS2"),
            "gl": (filiere("GL"), 3),
            "rt": (filiere("RT"), 3),
        }


def planifier(m, acteur="chef", **champs):
    valeurs = {
        "ec_id": m["ec"], "type": "CM", "enseignant_id": m["ens"].id, "classes": [m["gl"]],
        "debut": h(11, 8), "fin": h(11, 10), "mode": "en_ligne",
    } | champs  # fmt: skip
    with Session(db.engine) as s:
        return seances.planifier(s, s.get(Utilisateur, m[acteur].id), **valeurs)


def refus(m, code, **champs) -> str:
    with pytest.raises(ErreurSeance) as e:
        planifier(m, **champs)
    assert e.value.code == code, e.value.message
    return e.value.message


def test_planifier_une_seance(monde):
    s = planifier(monde)
    assert (s.statut, s.type) == ("planifiee", "CM")
    assert s.jitsi_room.startswith("edusmart-") and len(s.jitsi_room) > 20
    with Session(db.engine) as session:
        assert session.exec(select(AuditLog).where(AuditLog.objet_type == "seance")).one()


def test_cm_commun_a_deux_classes(monde):
    s = planifier(monde, classes=[monde["gl"], monde["rt"]])
    with Session(db.engine) as session:
        assert (
            len(session.exec(select(SeanceClasse).where(SeanceClasse.seance_id == s.id)).all()) == 2
        )


def test_conflit_d_enseignant_refuse_avec_un_message_clair(monde):
    planifier(monde)
    message = refus(
        monde, "conflit_enseignant", debut=h(11, 9), fin=h(11, 11), classes=[monde["rt"]]
    )
    assert message == "Jean Mbarga a déjà une séance du 11/01 à 08 h 00 au 11/01 à 10 h 00."


def test_conflit_de_classe(monde):
    planifier(monde)
    refus(
        monde, "conflit_classe", enseignant_id=monde["ens2"].id, debut=h(11, 9, 30), fin=h(11, 11)
    )


def test_conflit_de_salle_sans_tenir_compte_de_la_casse(monde):
    planifier(monde, mode="salle", salle="Amphi 300")
    message = refus(
        monde, "conflit_salle", mode="salle", salle="amphi  300", enseignant_id=monde["ens2"].id,
        classes=[monde["rt"]],
    )  # fmt: skip
    assert "amphi 300" in message


def test_seances_qui_se_touchent_ne_sont_pas_en_conflit(monde):
    planifier(monde)
    planifier(monde, debut=h(11, 10), fin=h(11, 12))


def test_seance_annulee_libere_le_creneau(monde):
    s = planifier(monde)
    with Session(db.engine) as session:
        seances.annuler(
            session, session.get(Utilisateur, monde["chef"].id), s.id, "Enseignant en mission"
        )
    planifier(monde)


@pytest.mark.parametrize(
    ("champs", "code"),
    [
        ({"type": "XX"}, "type_invalide"),
        ({"mode": "visio"}, "mode_invalide"),
        ({"mode": "salle"}, "salle_manquante"),
        ({"classes": []}, "classe_manquante"),
        ({"fin": h(11, 7)}, "creneau_invalide"),
        ({"fin": h(11, 18)}, "creneau_invalide"),
        ({"debut": datetime(2027, 1, 11, 8), "fin": datetime(2027, 1, 11, 10)}, "date_sans_fuseau"),
        (
            {"debut": h(1, 8).replace(year=2020), "fin": h(1, 10).replace(year=2020)},
            "creneau_passe",
        ),
        ({"ec_id": 9999}, "ec_introuvable"),
        ({"enseignant_id": 0}, "enseignant_introuvable"),
        ({"classes": [(9999, 3)]}, "filiere_introuvable"),
    ],
)
def test_saisies_refusees(monde, champs, code):
    refus(monde, code, **champs)


def test_type_hors_grille(monde):
    # EPD-GIT-3011 : CM 25, TD 6, TP 10 dans la grille ; on vide le TP pour le test.
    with Session(db.engine) as s:
        ec = s.get(import_grille.EC, monde["ec"])
        ec.tp = 0
        s.add(ec)
        s.commit()
    assert "pas d'heures de TP" in refus(monde, "type_hors_grille", type="TP")


def test_ec_hors_programme_du_niveau(monde):
    refus(monde, "ec_hors_programme", classes=[(monde["gl"][0], 4)])


def test_le_chef_reste_dans_son_departement(monde):
    autre = filiere("RT")
    with Session(db.engine) as s:
        f = s.get(Filiere, autre)
        f.departement_id = s.exec(select(Departement.id).where(Departement.sigle != "GIT")).first()
        s.add(f)
        s.commit()
    refus(monde, "hors_perimetre", classes=[monde["rt"]])
    planifier(monde, acteur="admin", classes=[monde["rt"]])  # l'administrateur partout


def test_le_compte_planifie_doit_etre_enseignant(monde):
    refus(monde, "enseignant_introuvable", enseignant_id=monde["chef"].id)


def test_reporter(monde):
    s = planifier(monde)
    with Session(db.engine) as session:
        r = seances.reporter(
            session,
            session.get(Utilisateur, monde["chef"].id),
            s.id,
            h(12, 8),
            h(12, 10),
            "Jour férié",
        )
    assert (r.debut_prevu.astimezone(DOUALA).day, r.motif) == (12, "Jour férié")
    # Reporter sur son propre créneau n'est pas un conflit avec soi-même.
    with Session(db.engine) as session:
        seances.reporter(
            session,
            session.get(Utilisateur, monde["chef"].id),
            s.id,
            h(12, 9),
            h(12, 11),
            "Ajustement",
        )


def test_reporter_sur_un_creneau_occupe(monde):
    s = planifier(monde)
    planifier(monde, debut=h(12, 8), fin=h(12, 10))
    with Session(db.engine) as session, pytest.raises(ErreurSeance, match="déjà une séance"):
        seances.reporter(
            session,
            session.get(Utilisateur, monde["chef"].id),
            s.id,
            h(12, 9),
            h(12, 11),
            "Jour férié",
        )


def test_annuler_exige_un_motif_et_fige_la_seance(monde):
    s = planifier(monde)
    with Session(db.engine) as session:
        with pytest.raises(ErreurSeance, match="motif"):
            seances.annuler(session, session.get(Utilisateur, monde["chef"].id), s.id, " ")
        seances.annuler(session, session.get(Utilisateur, monde["chef"].id), s.id, "Grève")
        with pytest.raises(ErreurSeance) as e:
            seances.annuler(session, session.get(Utilisateur, monde["chef"].id), s.id, "Encore")
        assert e.value.code == "seance_figee"


def test_seance_d_un_autre_departement_invisible(monde, compte):
    s = planifier(monde)
    autre_chef = compte(["chef_departement"], matricule="CHEF2")  # sans département
    with Session(db.engine) as session, pytest.raises(ErreurSeance) as e:
        seances.annuler(session, session.get(Utilisateur, autre_chef.id), s.id, "Pas le mien")
    assert e.value.code == "seance_introuvable"
    with Session(db.engine) as session, pytest.raises(ErreurSeance) as e:
        seances.annuler(session, session.get(Utilisateur, autre_chef.id), 9999, "Inconnue")
    assert e.value.code == "seance_introuvable"


def test_une_classe_par_filiere_niveau_et_annee(monde):
    planifier(monde)
    planifier(monde, debut=h(12, 8), fin=h(12, 10))
    with Session(db.engine) as s:
        assert len(s.exec(select(seances.Classe)).all()) == 1
        assert s.exec(select(seances.Classe)).one().annee_academique == "2026-2027"
