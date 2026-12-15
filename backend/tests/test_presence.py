"""Calcul de présence (SPEC F5), écrit avant le service : coupures, onglet caché, check-in
manqué, retard, et le critère du plan (102 min sur 120 = présent, 100 min = absent)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.services.presence import CheckIn, Signal, calculer

DEBUT = datetime(2027, 1, 11, 7, 0, tzinfo=UTC)  # 08 h 00 à Douala
FIN = DEBUT + timedelta(minutes=120)


def m(minutes: float) -> datetime:
    return DEBUT + timedelta(minutes=minutes)


def signaux(de: float, a: float, visible: bool = True) -> list[Signal]:
    """Un signal toutes les 30 s de la minute `de` (incluse) à la minute `a` (exclue)."""
    n = int((a - de) * 2)
    return [Signal(m(de + i / 2), visible) for i in range(n)]


def test_present_toute_la_seance():
    r = calculer(DEBUT, FIN, signaux(0, 120), [])
    assert (r.minutes_actives, r.taux, r.statut) == (120, 100, "present")
    assert r.arrive_a == DEBUT


@pytest.mark.parametrize(("actives", "statut"), [(102, "present"), (100, "absent")])
def test_critere_du_plan_85_pourcent(actives, statut):
    r = calculer(DEBUT, FIN, signaux(0, actives), [])
    assert r.minutes_actives == actives
    assert r.statut == statut
    assert r.taux == round(actives / 120 * 100, 1)


def test_coupure_reseau_non_comptee():
    r = calculer(DEBUT, FIN, signaux(0, 50) + signaux(70, 120), [])
    assert r.minutes_actives == 100
    assert r.statut == "absent"


def test_onglet_cache_court_compte_long_non_compte():
    court = signaux(0, 30) + signaux(30, 32, visible=False) + signaux(32, 120)
    assert calculer(DEBUT, FIN, court, []).minutes_actives == 120
    long = signaux(0, 30) + signaux(30, 35, visible=False) + signaux(35, 120)
    assert calculer(DEBUT, FIN, long, []).minutes_actives == 115


def test_check_in_manque_retire_le_temps_depuis_la_verification_precedente():
    tous = signaux(0, 120)
    checks = [
        CheckIn(m(20), m(20.5)),  # répondu en 30 s
        CheckIn(m(60), None),  # oublié : retire 20 → 60
        CheckIn(m(90), m(91.5)),  # répondu après 90 s : trop tard, retire 60 → 90
    ]
    r = calculer(DEBUT, FIN, tous, checks)
    assert r.minutes_actives == 50
    assert r.statut == "absent"


def test_premier_check_in_manque_retire_depuis_le_debut():
    r = calculer(DEBUT, FIN, signaux(0, 120), [CheckIn(m(10), None)])
    assert r.minutes_actives == 110


def test_retard_au_dela_de_10_minutes():
    r = calculer(DEBUT, FIN, signaux(12, 120), [])
    assert r.taux == 90 and r.statut == "en_retard"
    assert r.arrive_a == m(12)
    assert calculer(DEBUT, FIN, signaux(10, 120), []).statut == "present"  # 10 min pile : à l'heure


def test_signaux_hors_seance_ignores_et_doublons_sans_effet():
    avant_apres = signaux(-10, 0) + signaux(120, 130)
    doublons = signaux(0, 60) + signaux(0, 60)
    r = calculer(DEBUT, FIN, avant_apres + doublons, [])
    assert r.minutes_actives == 60


def test_aucun_signal():
    r = calculer(DEBUT, FIN, [], [])
    assert (r.minutes_actives, r.taux, r.statut, r.arrive_a) == (0, 0, "absent", None)


def test_seuil_parametrable_et_seance_vide():
    assert calculer(DEBUT, FIN, signaux(0, 100), [], seuil=80).statut == "present"
    with pytest.raises(ValueError):
        calculer(FIN, DEBUT, [], [])


def test_scan_du_qr_code_compte_jusqu_a_la_fin():
    assert calculer(DEBUT, FIN, [], [], en_salle_depuis=m(5)).statut == "present"
    r = calculer(DEBUT, FIN, [], [], en_salle_depuis=m(15))
    assert (r.taux, r.statut, r.arrive_a) == (87.5, "en_retard", m(15))
    assert calculer(DEBUT, FIN, [], [], en_salle_depuis=m(20)).statut == "absent"
    # hybride : en ligne au début, puis arrivé en salle
    assert calculer(DEBUT, FIN, signaux(0, 10), [], en_salle_depuis=m(10)).taux == 100
