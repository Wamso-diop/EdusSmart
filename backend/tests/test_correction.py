"""Correction automatique des réponses de CC (SPEC F7). Décisions du 15/12 : QCM multiple au
prorata des bonnes cases, points négatifs optionnels, jamais moins de 0 sur une question."""

import pytest

from app.services.correction import noter


@pytest.mark.parametrize(("valeur", "points"), [(2, 2.0), (3, 0.0), (None, 0.0), ("2", 0.0)])
def test_une_seule_reponse(valeur, points):
    assert noter("qcm_unique", valeur, bareme=2, bonnes=[2]) == points
    assert noter("vrai_faux", valeur, bareme=2, bonnes=[2]) == points


@pytest.mark.parametrize(
    ("valeur", "negatifs", "points"),
    [
        ([1, 2, 3], False, 3.0),  # tout juste
        ([1], False, 1.0),  # 1 bonne sur 3
        ([1, 2, 4], False, 2.0),  # sans négatifs, la mauvaise case ne coûte rien
        ([1, 2, 4], True, 1.0),  # avec négatifs, elle retire autant qu'une bonne
        ([4, 5], True, 0.0),  # plancher à 0
        ([1, 1, 1], False, 1.0),  # doublons ignorés
        ([], True, 0.0),
        (None, False, 0.0),
        ("1", False, 0.0),
    ],
)
def test_qcm_multiple_au_prorata(valeur, negatifs, points):
    assert noter("qcm_multiple", valeur, bareme=3, bonnes=[1, 2, 3], negatifs=negatifs) == points


def test_arrondi_au_centieme():
    assert noter("qcm_multiple", [1], bareme=1, bonnes=[1, 2, 3]) == 0.33


@pytest.mark.parametrize(
    ("valeur", "points"),
    [("Théorème de Rolle", 1.0), ("  theoreme   DE rolle ", 1.0), ("Rolle", 1.0), ("Taylor", 0.0),
     ("", 0.0), (None, 0.0), (3, 0.0)],
)  # fmt: skip
def test_reponse_courte_texte(valeur, points):
    assert (
        noter("courte_texte", valeur, bareme=1, attendus=["Théorème de Rolle", "Rolle"]) == points
    )


@pytest.mark.parametrize(
    ("valeur", "points"),
    [("3,14", 2.0), ("3.15", 2.0), (3.13, 2.0), ("3.2", 0.0), ("pi", 0.0), (None, 0.0),
     (True, 0.0), ("nan", 0.0)],
)  # fmt: skip
def test_reponse_courte_nombre_avec_tolerance(valeur, points):
    assert noter("courte_nombre", valeur, bareme=2, attendus=["3,14"], tolerance=0.01) == points


def test_nombre_sans_tolerance_exact():
    assert noter("courte_nombre", "12", bareme=1, attendus=["12"]) == 1.0
    assert noter("courte_nombre", "12.001", bareme=1, attendus=["12"]) == 0.0


def test_redigee_reste_a_corriger_par_l_enseignant():
    assert noter("redigee", "Ma réponse", bareme=5) is None


def test_type_inconnu_refuse():
    with pytest.raises(ValueError):
        noter("dessin", 1, bareme=1)
