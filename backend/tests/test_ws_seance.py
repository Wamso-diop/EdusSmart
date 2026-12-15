"""WebSocket de séance : authentification, signaux de présence, « Je suis là », fin."""

from datetime import timedelta

import pytest
from sqlmodel import Session, select
from starlette.websockets import WebSocketDisconnect

from app.core import db, horloge
from app.models import CheckIn, Heartbeat, Utilisateur
from app.services import deroulement
from app.ws import seance as ws
from tests.test_deroulement import agir, classe  # noqa: F401  (fixture)
from tests.test_seances import h, monde  # noqa: F401  (fixture)


class Horloge:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def salle(classe, connecter, monkeypatch):  # noqa: F811
    """Séance démarrée à 8 h ; jetons émis avant de régler l'horloge."""
    jetons = {
        nom: connecter(u.matricule)["Authorization"].split()[1]
        for nom, u in classe["etus"].items()
        if nom != "attente"
    }
    jetons["ens"] = connecter("ENS1")["Authorization"].split()[1]
    montre = Horloge(h(11, 8))
    monkeypatch.setattr(horloge, "maintenant", montre)
    monkeypatch.setattr(ws, "instants_verification", lambda seance: [])
    ws._VERIFICATIONS.clear()
    return {**classe, "jetons": jetons, "montre": montre}


def ouvrir(client, salle, qui):
    c = client.websocket_connect(f"/ws/seances/{salle['seance']}")
    s = c.__enter__()
    s.send_json({"type": "auth", "jeton": salle["jetons"][qui]})
    return c, s


def refus(client, salle, qui):
    c, s = ouvrir(client, salle, qui)
    code = s.receive_json()["code"]
    c.__exit__(None, None, None)
    return code


def test_refus(client, salle):
    assert refus(client, salle, "assidu") == "seance_fermee"  # pas encore démarrée
    agir(deroulement.demarrer, salle["ens"], salle["seance"])
    assert refus(client, salle, "rt") == "seance_introuvable"  # autre classe
    assert (
        refus(client, salle, "ens") == "seance_introuvable"
    )  # l'enseignant n'envoie pas de signaux
    salle["jetons"]["faux"] = "abc"
    assert refus(client, salle, "faux") == "non_authentifie"
    with client.websocket_connect(f"/ws/seances/{salle['seance']}") as s:
        s.send_text("pas du json")
        with pytest.raises(WebSocketDisconnect):  # fermé sans réponse
            s.receive_json()


def test_signaux_horodates_par_le_serveur_et_anti_rafale(client, salle):
    agir(deroulement.demarrer, salle["ens"], salle["seance"])
    c, s = ouvrir(client, salle, "assidu")
    assert s.receive_json() == {"type": "bienvenue"}

    def envoyer(message, avance):
        s.send_json(message)
        assert s.receive_json() == {"type": "recu"}
        salle["montre"].t += timedelta(seconds=avance)

    envoyer({"type": "signal", "visible": True, "horodatage": "2000-01-01"}, 10)
    envoyer({"type": "signal", "visible": True}, 20)  # trop rapproché : ignoré
    s.send_json({"type": "inconnu"})
    s.send_json(["liste"])
    envoyer({"type": "signal", "visible": False}, 30)
    envoyer({"type": "signal"}, 0)
    c.__exit__(None, None, None)
    with Session(db.engine) as db_s:
        hb = db_s.exec(select(Heartbeat).order_by(Heartbeat.id)).all()
    assert [(x.horodatage, x.visible) for x in hb] == [
        (h(11, 8), True), (h(11, 8, 0) + timedelta(seconds=30), False), (h(11, 8, 1), True),
    ]  # fmt: skip


def test_je_suis_la(client, salle, monkeypatch):
    agir(deroulement.demarrer, salle["ens"], salle["seance"])
    monkeypatch.setattr(ws, "instants_verification", lambda seance: [h(11, 8, 1), h(11, 7)])
    salle["montre"].t = h(11, 8)
    c, s = ouvrir(client, salle, "assidu")
    assert s.receive_json() == {"type": "bienvenue"}
    salle["montre"].t = h(11, 8, 1)
    demande = s.receive_json()  # l'instant passé (7 h) n'est pas envoyé, 8 h 01 l'est
    assert demande["type"] == "je_suis_la" and demande["delai"] == 60
    s.send_json({"type": "present", "id": demande["id"] + 999})  # pas le sien : ignoré
    salle["montre"].t = h(11, 8, 1) + timedelta(seconds=20)
    s.send_json({"type": "present", "id": demande["id"]})
    s.send_json({"type": "signal"})
    assert s.receive_json() == {"type": "recu"}  # la réponse précédente est traitée
    c.__exit__(None, None, None)
    with Session(db.engine) as db_s:
        check = db_s.get(CheckIn, demande["id"])
    assert check.repondu_a == h(11, 8, 1) + timedelta(seconds=20)


def test_fin_de_seance(client, salle):
    agir(deroulement.demarrer, salle["ens"], salle["seance"])
    c, s = ouvrir(client, salle, "assidu")
    s.receive_json()
    agir(deroulement.terminer, salle["ens"], salle["seance"])
    s.send_json({"type": "signal"})
    assert s.receive_json() == {"type": "fin"}
    c.__exit__(None, None, None)


def test_instants_tires_au_hasard_dans_la_seance(classe, monkeypatch):  # noqa: F811
    monkeypatch.setattr(horloge, "maintenant", lambda: h(11, 8))
    agir(deroulement.demarrer, classe["ens"], classe["seance"])
    ws._VERIFICATIONS.clear()
    with Session(db.engine) as s:
        seance = s.get(ws.Seance, classe["seance"])
        instants = ws.instants_verification(seance)
        assert ws.instants_verification(seance) is instants  # mémorisés
    assert len(instants) in (2, 3) and instants == sorted(instants)
    assert all(h(11, 8, 12) <= t <= h(11, 9, 48) for t in instants)
    assert Utilisateur  # import utilisé par les fixtures


def test_thermometre_anonyme(client, salle):
    from app.services import comprehension
    from app.services.seances import ErreurSeance

    sid = salle["seance"]
    agir(deroulement.demarrer, salle["ens"], sid)
    url = f"/seances/{sid}/comprehension"
    entete = {qui: {"Authorization": f"Bearer {j}"} for qui, j in salle["jetons"].items()}
    for qui, niveaux in (("assidu", ["perdu", "clair"]), ("retard", ["moitie", "nimporte"])):
        c, s = ouvrir(client, salle, qui)
        s.receive_json()
        for n in niveaux:
            s.send_json({"type": "comprehension", "niveau": n})
        s.send_json({"type": "signal"})
        acks = [s.receive_json() for _ in range(len(niveaux))]  # « nimporte » : pas d'accusé
        assert acks == [{"type": "recu"}] * len(niveaux)
        c.__exit__(None, None, None)

    assert client.get(url, headers=entete["ens"]).json() == {"clair": 1, "moitie": 1, "perdu": 0}
    assert client.get(url, headers=entete["assidu"]).status_code == 403
    with pytest.raises(ErreurSeance):  # la séance d'un autre enseignant
        agir(deroulement.comprehension, salle["autre"], sid)
    salle["montre"].t += timedelta(minutes=11)  # avis périmés
    assert client.get(url, headers=entete["ens"]).json() == {"clair": 0, "moitie": 0, "perdu": 0}
    salle["montre"].t -= timedelta(minutes=11)
    agir(deroulement.terminer, salle["ens"], sid)
    assert sid not in comprehension._AVIS
