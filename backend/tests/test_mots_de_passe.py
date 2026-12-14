import pytest

from app.services.mots_de_passe import erreurs_mot_de_passe, mot_de_passe_provisoire


@pytest.mark.parametrize(
    "mdp",
    [
        "court",
        "123456789",
        "1234567890",
        "azertyuiop",
        "AzErTyUiOp",
        "aaaaaaaaaaaa",
        "ababababab",
        "9876543210",
        "7890123456",
        "motdepasse",
        "MotDePasse123",
        "Cameroun2026",
        "polytechnique",
        "x" * 129,
    ],
)
def test_mots_de_passe_refuses(mdp):
    assert erreurs_mot_de_passe(mdp)


@pytest.mark.parametrize("mdp", ["cheval-agrafe-pile-42", "la pluie de Bonabéri", "Kx7mPq2wRt"])
def test_mots_de_passe_acceptes_sans_regle_de_composition(mdp):
    assert erreurs_mot_de_passe(mdp) == []


def test_refuse_matricule_et_email():
    assert erreurs_mot_de_passe("19g00123-secret", matricule="19G00123")
    assert erreurs_mot_de_passe("aicha.ndjock-2026", email="aicha.ndjock@enspd.cm")
    assert erreurs_mot_de_passe("aicha.ndjock-2026", email="ab@enspd.cm") == []  # trop court


def test_mot_de_passe_provisoire():
    vus = {mot_de_passe_provisoire() for _ in range(50)}
    assert len(vus) == 50
    for mdp in vus:
        assert len(mdp) == 10 and erreurs_mot_de_passe(mdp) == []
        assert not set(mdp) & set("0O1lI")  # recopié à la main : pas de caractère ambigu
