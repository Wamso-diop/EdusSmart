"""QR code tournant des séances en salle : jeton de 30 s, scan, présence à la clôture."""

from datetime import timedelta

from sqlmodel import Session, select

from app.core import db
from app.models import Presence
from app.services import deroulement, qr
from tests.test_deroulement import agir, classe, horloge_a  # noqa: F401  (fixture)
from tests.test_seances import h, monde, planifier  # noqa: F401  (fixture)


def test_jeton_tourne_toutes_les_30_secondes():
    t = h(11, 8)
    j, reste = qr.jeton(1, t)
    assert reste == 30 and len(j) == 24
    assert qr.valide(1, j, t + timedelta(seconds=45))  # tranche précédente encore acceptée
    assert not qr.valide(1, j, t + timedelta(seconds=60))
    assert not qr.valide(2, j, t)  # propre à la séance
    assert qr.jeton(1, t + timedelta(seconds=30))[0] != j


def test_scan_en_salle_puis_presence(client, monde, compte, connecter, monkeypatch):  # noqa: F811
    gl, niveau = monde["gl"]
    seance = planifier(monde, mode="salle", salle="B12")
    sid = seance.id
    etu = compte(["etudiant"], filiere_id=gl, niveau=niveau)
    tard = compte(["etudiant"], filiere_id=gl, niveau=niveau)
    rt = compte(["etudiant"], filiere_id=monde["rt"][0], niveau=niveau)
    ens, e1, e2, e3 = (connecter(x) for x in ("ENS1", etu.matricule, tard.matricule, rt.matricule))
    url = f"/seances/{sid}"

    horloge_a(monkeypatch, h(11, 8))
    assert client.get(f"{url}/qr", headers=ens).json()["detail"]["code"] == "qr_indisponible"
    client.post(f"{url}/demarrer", headers=ens)
    salle = client.get(f"{url}/salle", headers=e1).json()
    assert (salle["role"], salle["salle"]) == ("etudiant", None)  # pas de Jitsi en salle
    code = client.get(f"{url}/qr", headers=ens).json()
    assert code["expire_dans"] == 30
    assert client.get(f"{url}/qr", headers=e1).status_code == 403

    horloge_a(monkeypatch, h(11, 8, 2))
    r = client.post(f"{url}/scan", headers=e1, json={"jeton": code["jeton"]})  # vieux de 2 min
    assert (r.status_code, r.json()["detail"]["code"]) == (400, "qr_expire")
    horloge_a(monkeypatch, h(11, 8, 0) + timedelta(seconds=20))
    assert client.post(f"{url}/scan", headers=e1, json={"jeton": code["jeton"]}).status_code == 200
    assert client.post(f"{url}/scan", headers=e3, json={"jeton": code["jeton"]}).status_code == 404

    horloge_a(monkeypatch, h(11, 8, 30))
    nouveau = client.get(f"{url}/qr", headers=ens).json()["jeton"]
    assert client.post(f"{url}/scan", headers=e2, json={"jeton": nouveau}).status_code == 200
    premier = client.post(f"{url}/scan", headers=e1, json={"jeton": nouveau}).json()["arrive_a"]
    assert premier.startswith("2027-01-11T07:00:20")  # le premier scan fait foi

    horloge_a(monkeypatch, h(11, 10))
    client.post(f"{url}/terminer", headers=ens)
    with Session(db.engine) as s:
        res = {p.etudiant_id: p.statut for p in s.exec(select(Presence))}
    assert res == {etu.id: "present", tard.id: "absent"}
    assert client.post(f"{url}/scan", headers=e1, json={"jeton": nouveau}).status_code == 400
    assert deroulement.PRESENTIEL == ("salle", "hybride")
