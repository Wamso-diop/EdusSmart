from datetime import timedelta

import jwt
import pytest

from app.core import horloge, security


def test_hachage_argon2():
    h = security.hacher("cheval-agrafe-pile-42")
    assert h.startswith("$argon2id$")
    assert security.verifier("cheval-agrafe-pile-42", h)[0]
    assert not security.verifier("autre-mot-de-passe", h)[0]


def test_jeton_acces_aller_retour(settings):
    jeton, duree = security.creer_jeton_acces(7, ["etudiant"], provisoire=False)
    charge = security.lire_jeton_acces(jeton)
    assert (charge["sub"], charge["roles"], charge["typ"], duree) == (
        "7",
        ["etudiant"],
        "acces",
        900,
    )


def test_jeton_expire_refuse(settings, monkeypatch):
    passe = horloge.maintenant() - timedelta(minutes=16)
    monkeypatch.setattr(horloge, "maintenant", lambda: passe)
    jeton, _ = security.creer_jeton_acces(7, [], provisoire=False)
    with pytest.raises(jwt.ExpiredSignatureError):
        security.lire_jeton_acces(jeton)


def test_jeton_falsifie_ou_autre_cle_refuse(settings):
    jeton, _ = security.creer_jeton_acces(7, ["etudiant"], provisoire=False)
    with pytest.raises(jwt.InvalidTokenError):
        security.lire_jeton_acces(jeton[:-3] + "abc")
    autre = jwt.encode(
        {"sub": "7", "typ": "acces", "iat": 0, "exp": 9999999999}, "x" * 40, algorithm="HS256"
    )
    with pytest.raises(jwt.InvalidSignatureError):
        security.lire_jeton_acces(autre)


def test_alg_none_refuse(settings):
    sans_signature = jwt.encode(
        {"sub": "1", "typ": "acces", "iat": 0, "exp": 9999999999, "roles": ["admin"]},
        key=None,
        algorithm="none",
    )
    with pytest.raises(jwt.InvalidTokenError):
        security.lire_jeton_acces(sans_signature)


def test_mauvais_type_refuse(settings):
    s = settings
    autre = jwt.encode(
        {"sub": "1", "typ": "refresh", "iat": 0, "exp": 9999999999}, s.jwt_secret, algorithm="HS256"
    )
    with pytest.raises(jwt.InvalidTokenError):
        security.lire_jeton_acces(autre)


def test_jeton_rafraichissement_stocke_en_empreinte():
    clair, emp = security.nouveau_jeton_rafraichissement()
    assert len(clair) >= 40 and emp == security.empreinte(clair) and clair not in emp
