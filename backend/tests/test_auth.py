import json
from datetime import timedelta

import pytest
from sqlmodel import Session, select

from app.core import db, horloge
from app.models import AuditLog, JetonRafraichissement, Utilisateur
from tests.conftest import MDP

COOKIE = "edusmart_session"


def _connexion(client, identifiant, mdp=MDP):
    return client.post("/auth/connexion", json={"identifiant": identifiant, "mot_de_passe": mdp})


def _poser_cookie(client, valeur):
    client.cookies.clear()
    # cookiejar ajoute « .local » aux hôtes sans point : le domaine doit l'inclure.
    client.cookies.set(COOKIE, valeur, domain="testserver.local", path="/auth")


def _audit(action):
    with Session(db.engine) as s:
        return s.exec(select(AuditLog).where(AuditLog.action == action)).all()


# --- Connexion ----------------------------------------------------------------------


def test_connexion_par_matricule_et_par_email(client, compte):
    compte(["etudiant"], matricule="19G00123", email="aicha@enspd.cm")
    for ident in ("19G00123", "AICHA@enspd.cm", "  19G00123 "):
        r = _connexion(client, ident)
        assert r.status_code == 200, ident
        corps = r.json()
        assert corps["utilisateur"]["roles"] == ["etudiant"]
        assert corps["expire_dans"] == 900
        assert "mot_de_passe" not in json.dumps(corps)


def test_cookie_de_session_protege(client, compte):
    compte(matricule="19G00123")
    r = _connexion(client, "19G00123")
    entete = r.headers["set-cookie"].lower()
    for attribut in ("httponly", "secure", "samesite=strict", "path=/auth", "max-age=2592000"):
        assert attribut in entete
    assert r.headers["cache-control"] == "no-store"


def test_meme_message_compte_inconnu_ou_mauvais_mot_de_passe(client, compte):
    compte(matricule="19G00123")
    inconnu = _connexion(client, "19G99999")
    mauvais = _connexion(client, "19G00123", "pas-le-bon-mot")
    assert inconnu.status_code == mauvais.status_code == 401
    assert inconnu.json() == mauvais.json()
    assert inconnu.json()["detail"]["code"] == "identifiants_invalides"


def test_compte_desactive_refuse(client, compte):
    compte(matricule="19G00123", actif=False)
    assert _connexion(client, "19G00123").status_code == 401


def test_verrouillage_par_appareil_puis_deverrouillage(client, compte, monkeypatch):
    compte(matricule="19G00123")
    for _ in range(5):
        assert _connexion(client, "19G00123", "mauvais-mot").status_code == 401
    # Bloqué pour cet appareil : même le bon mot de passe reçoit la réponse générique.
    r = _connexion(client, "19G00123")
    assert r.status_code == 401
    assert "bloquée 15 minutes" in r.json()["detail"]["message"]

    plus_tard = horloge.maintenant() + timedelta(minutes=16)
    monkeypatch.setattr(horloge, "maintenant", lambda: plus_tard)
    monkeypatch.setattr("time.monotonic", lambda: 10**9)  # la fenêtre du limiteur est passée
    assert _connexion(client, "19G00123").status_code == 200


def test_un_tiers_ne_bloque_pas_l_etudiant(base, compte):
    """5 échecs depuis l'appareil d'un tiers ne bloquent pas l'étudiant sur le sien (M2)."""
    from app.services import auth

    compte(matricule="19G00123")
    with Session(db.engine) as s:
        for _ in range(5):
            with pytest.raises(auth.IdentifiantsInvalides):
                auth.authentifier(s, "19G00123", "mauvais-mot", ip="10.0.0.66")
        assert auth.authentifier(s, "19g00123", MDP, ip="41.202.1.2").matricule == "19G00123"


def test_compte_bloque_apres_20_echecs_de_toutes_origines(base, compte):
    from app.services import auth

    compte(matricule="19G00123")
    with Session(db.engine) as s:
        for i in range(20):
            with pytest.raises(auth.IdentifiantsInvalides):
                auth.authentifier(s, "19G00123", "mauvais-mot", ip=f"10.0.{i}.1")
        with pytest.raises(auth.IdentifiantsInvalides):
            auth.authentifier(s, "19G00123", MDP, ip="41.202.1.2")
    assert len(_audit("compte.verrouille")) == 1


def test_compte_inconnu_et_compte_bloque_indiscernables(client, compte):
    """Ni le code, ni le message ne révèlent qu'un matricule existe (M1)."""
    compte(matricule="19G00123")
    reponses = [_connexion(client, ident, "mauvais-mot") for ident in ["19G00123"] * 6]
    inconnus = [_connexion(client, "19G99999", "mauvais-mot") for _ in range(6)]
    assert {(r.status_code, r.text) for r in reponses + inconnus} == {(401, reponses[0].text)}


def test_succes_remet_le_compteur_d_echecs_a_zero(client, compte):
    compte(matricule="19G00123")
    for _ in range(4):
        _connexion(client, "19G00123", "mauvais-mot")
    assert _connexion(client, "19G00123").status_code == 200
    with Session(db.engine) as s:
        assert s.exec(select(Utilisateur)).one().echecs_connexion == 0


def test_limite_par_ip_ne_compte_que_les_echecs(client, compte, monkeypatch):
    from app.routers import auth
    from app.services.limiteur import LimiteurIP

    monkeypatch.setattr(auth, "_limiteur", LimiteurIP(10))
    compte(matricule="19G00123")
    for _ in range(15):  # une salle entière derrière la même adresse
        assert _connexion(client, "19G00123").status_code == 200
    for i in range(10):
        assert _connexion(client, f"19G9{i:04d}").status_code == 401
    r = _connexion(client, "19G00123")
    assert r.status_code == 429 and r.headers["retry-after"] == "300"


def test_matricule_insensible_a_la_casse(client, compte):
    compte(matricule="19G00123")
    assert _connexion(client, "19g00123").status_code == 200


def test_adresse_ip_lue_sans_croire_l_entete_du_client():
    from starlette.requests import Request

    from app.core.reseau import ip_client

    req = Request(
        {"type": "http", "client": ("41.202.9.9", 1), "headers": [(b"x-forwarded-for", b"1.2.3.4")]}
    )
    assert ip_client(req) == "41.202.9.9"


# --- Accès aux routes ---------------------------------------------------------------


def test_moi_exige_un_jeton(client, compte, connecter):
    compte(matricule="19G00123")
    assert client.get("/auth/moi").status_code == 401
    assert client.get("/auth/moi", headers={"Authorization": "Bearer abc"}).status_code == 401
    assert client.get("/auth/moi", headers={"Authorization": "Basic abc"}).status_code == 401
    r = client.get("/auth/moi", headers=connecter("19G00123"))
    assert r.status_code == 200 and r.json()["matricule"] == "19G00123"


def test_compte_desactive_apres_connexion_perd_l_acces(client, compte, connecter):
    u = compte(matricule="19G00123")
    entetes = connecter("19G00123")
    with Session(db.engine) as s:
        x = s.get(Utilisateur, u.id)
        x.actif = False
        s.add(x)
        s.commit()
    assert client.get("/auth/moi", headers=entetes).status_code == 401


# --- Sessions : rotation, réutilisation, déconnexion --------------------------------


def test_rafraichissement_avec_rotation(client, compte):
    compte(matricule="19G00123")
    _connexion(client, "19G00123")
    premier = client.cookies[COOKIE]
    r = client.post("/auth/rafraichir")
    assert r.status_code == 200 and r.json()["jeton_acces"]
    assert client.cookies[COOKIE] != premier


def test_rafraichissement_sans_cookie_ou_inconnu(client, base):
    assert client.post("/auth/rafraichir").status_code == 401
    _poser_cookie(client, "jeton-invente")
    assert client.post("/auth/rafraichir").json()["detail"]["code"] == "session_invalide"


def test_deux_onglets_au_demarrage_delai_de_grace(client, compte):
    """Le même jeton présenté deux fois aussitôt (deux onglets, réponse perdue) ne coupe rien."""
    compte(matricule="19G00123")
    _connexion(client, "19G00123")
    jeton = client.cookies[COOKIE]
    assert client.post("/auth/rafraichir").status_code == 200
    _poser_cookie(client, jeton)
    assert client.post("/auth/rafraichir").status_code == 200
    assert _audit("session.reutilisation") == []


def test_reutilisation_apres_le_delai_revoque_toute_la_session(client, compte, monkeypatch):
    compte(matricule="19G00123")
    _connexion(client, "19G00123")
    vole = client.cookies[COOKIE]
    assert client.post("/auth/rafraichir").status_code == 200
    legitime = client.cookies[COOKIE]

    plus_tard = horloge.maintenant() + timedelta(seconds=61)
    monkeypatch.setattr(horloge, "maintenant", lambda: plus_tard)
    _poser_cookie(client, vole)  # l'attaquant rejoue le jeton déjà utilisé
    assert client.post("/auth/rafraichir").status_code == 401
    _poser_cookie(client, legitime)  # toute la session est révoquée, même pour le titulaire
    assert client.post("/auth/rafraichir").status_code == 401
    assert len(_audit("session.reutilisation")) == 1


def test_echec_du_rafraichissement_efface_le_cookie(client, base):
    _poser_cookie(client, "jeton-invente")
    r = client.post("/auth/rafraichir")
    assert r.status_code == 401
    assert 'edusmart_session=""' in r.headers["set-cookie"]
    assert "max-age=0" in r.headers["set-cookie"].lower()


def test_session_expiree_apres_30_jours(client, compte, monkeypatch):
    compte(matricule="19G00123")
    _connexion(client, "19G00123")
    plus_tard = horloge.maintenant() + timedelta(days=31)
    monkeypatch.setattr(horloge, "maintenant", lambda: plus_tard)
    assert client.post("/auth/rafraichir").status_code == 401


def test_deconnexion_revoque_la_session(client, compte):
    compte(matricule="19G00123")
    _connexion(client, "19G00123")
    ancien = client.cookies[COOKIE]
    client.post("/auth/rafraichir")  # rotation : l'ancien entre dans le délai de grâce
    jeton = client.cookies[COOKIE]
    assert client.post("/auth/deconnexion").status_code == 204
    for valeur in (jeton, ancien):  # même dans le délai de grâce, une session fermée l'est
        _poser_cookie(client, valeur)
        assert client.post("/auth/rafraichir").status_code == 401
    assert _audit("session.reutilisation") == []
    assert client.post("/auth/deconnexion").status_code == 204  # sans session : sans erreur


def test_sessions_d_appareils_differents_independantes(client, compte):
    compte(matricule="19G00123")
    _connexion(client, "19G00123")
    telephone = client.cookies[COOKIE]
    _connexion(client, "19G00123")
    ordinateur = client.cookies[COOKIE]
    client.post("/auth/deconnexion")  # déconnecte l'ordinateur seulement
    _poser_cookie(client, telephone)
    assert client.post("/auth/rafraichir").status_code == 200
    with Session(db.engine) as s:
        assert len(s.exec(select(JetonRafraichissement)).all()) == 3
    assert ordinateur != telephone


# --- Mot de passe provisoire et changement ------------------------------------------


def test_mot_de_passe_provisoire_bloque_les_autres_routes(client, compte, connecter):
    compte(["scolarite"], matricule="SCO1", provisoire=True)
    entetes = connecter("SCO1")
    assert client.get("/auth/moi", headers=entetes).json()["doit_changer_mdp"] is True
    r = client.post("/comptes/reinitialiser", json={"identifiant": "x"}, headers=entetes)
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "changement_mot_de_passe_requis"


def test_changement_de_mot_de_passe(client, compte, connecter):
    compte(["scolarite"], matricule="SCO1", provisoire=True)
    ancien = connecter("SCO1")
    r = client.post(
        "/auth/mot-de-passe",
        headers=ancien,
        json={"actuel": MDP, "nouveau": "riviere-wouri-du-soir"},
    )
    assert r.status_code == 200
    assert r.json()["utilisateur"]["doit_changer_mdp"] is False
    nouveau = {"Authorization": f"Bearer {r.json()['jeton_acces']}"}

    # L'ancien jeton d'accès ne vaut plus rien, le nouveau ouvre les routes.
    assert client.get("/auth/moi", headers=ancien).status_code == 401
    assert (
        client.post(
            "/comptes/reinitialiser", json={"identifiant": "inconnu"}, headers=nouveau
        ).status_code
        == 404
    )
    assert _connexion(client, "SCO1").status_code == 401
    assert _connexion(client, "SCO1", "riviere-wouri-du-soir").status_code == 200
    entree = _audit("compte.mot_de_passe_change")
    assert len(entree) == 1 and entree[0].apres_json is None


def test_changement_ferme_les_autres_sessions(client, compte, connecter):
    compte(matricule="19G00123")
    entetes = connecter("19G00123")
    autre_appareil = client.cookies[COOKIE]
    client.post(
        "/auth/mot-de-passe",
        headers=entetes,
        json={"actuel": MDP, "nouveau": "riviere-wouri-du-soir"},
    )
    _poser_cookie(client, autre_appareil)
    assert client.post("/auth/rafraichir").status_code == 401
    assert _audit("session.reutilisation") == []  # pas une fausse alerte de vol (I2)


def test_changement_refuse(client, compte, connecter):
    compte(matricule="19G00123", provisoire=True)
    entetes = connecter("19G00123")
    cas = [
        ("mauvais-actuel", "riviere-wouri-du-soir", "actuel est incorrect"),
        (MDP, "court", "10 caractères"),
        (MDP, "azertyuiop", "trop courant"),
        (MDP, "mon-19g00123-perso", "matricule"),
        (MDP, MDP, "différent de l'actuel"),
    ]
    for actuel, nouveau, attendu in cas:
        r = client.post(
            "/auth/mot-de-passe", headers=entetes, json={"actuel": actuel, "nouveau": nouveau}
        )
        assert r.status_code == 422, nouveau
        assert r.json()["detail"]["code"] == "mot_de_passe_refuse"
        assert attendu in r.json()["detail"]["message"], nouveau


def test_journal_d_audit_sans_secret(client, compte, connecter):
    compte(matricule="19G00123")
    entetes = connecter("19G00123")
    client.post(
        "/auth/mot-de-passe",
        headers=entetes,
        json={"actuel": MDP, "nouveau": "riviere-wouri-du-soir"},
    )
    with Session(db.engine) as s:
        tout = " ".join(f"{a.avant_json} {a.apres_json}" for a in s.exec(select(AuditLog)).all())
    assert MDP not in tout and "riviere" not in tout and "argon2" not in tout


def test_audit_retire_les_cles_sensibles():
    from app.services.audit import _propre

    assert json.loads(_propre({"nom": "A", "mot_de_passe": "x", "hash": "y", "jeton": "z"})) == {
        "nom": "A"
    }
