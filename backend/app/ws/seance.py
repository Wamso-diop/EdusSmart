"""WebSocket d'une séance en cours (SPEC F5) : signaux de présence et « Je suis là ».

Protocole (JSON) :
- le client envoie d'abord {"type": "auth", "jeton": "<jeton d'accès>"} (un navigateur ne peut pas
  poser d'en-tête Authorization sur un WebSocket, et un jeton dans l'URL finirait dans les logs) ;
- puis {"type": "signal", "visible": true|false} toutes les 30 s ; le serveur répond
  {"type": "recu"} (la page sait ainsi que la liaison est vivante) ;
- le serveur envoie {"type": "je_suis_la", "id": n, "delai": 60} 2 ou 3 fois par séance, à des
  instants tirés au hasard ; le client répond {"type": "present", "id": n} ;
- {"type": "comprehension", "niveau": "clair"|"moitie"|"perdu"} quand l'étudiant dit s'il suit
  (thermomètre) ; le serveur répond {"type": "recu"} ;
- {"type": "fin"} quand l'enseignant termine la séance.
L'heure de chaque signal est celle du serveur : celle du client n'est jamais crue.
"""

import asyncio
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlmodel import Session

from app.core import db, horloge
from app.core.deps import utilisateur_du_jeton
from app.models import CheckIn, Heartbeat, Seance
from app.services import comprehension, deroulement

router = APIRouter()

DELAI_AUTH = 5  # secondes pour s'authentifier
SIGNAL_MIN = timedelta(seconds=20)  # signaux plus rapprochés ignorés (anti-rafale)
# shortcut: instants des « Je suis là » gardés en mémoire (un seul worker uvicorn) ; perdus au
# redémarrage, ils sont alors retirés au hasard. À mettre en base si l'on passe à plusieurs workers.
_VERIFICATIONS: dict[int, list[datetime]] = {}


def instants_verification(seance: Seance) -> list[datetime]:
    """2 ou 3 instants au hasard entre 10 % et 90 % de la durée prévue."""
    if seance.id not in _VERIFICATIONS:
        hasard = secrets.SystemRandom()
        duree = (seance.fin_prevue - seance.debut_reel).total_seconds()
        _VERIFICATIONS[seance.id] = sorted(
            seance.debut_reel + timedelta(seconds=hasard.uniform(0.1, 0.9) * duree)
            for _ in range(hasard.choice((2, 3)))
        )
    return _VERIFICATIONS[seance.id]


def _admis(jeton: object, seance_id: int) -> tuple[int, list[datetime]] | str:
    """Identifiant de l'étudiant et instants de vérification, ou le code du refus."""
    with Session(db.engine) as s:
        u = utilisateur_du_jeton(s, jeton) if isinstance(jeton, str) else None
        if u is None:
            return "non_authentifie"
        if u.doit_changer_mdp or u.inscription_statut in ("en_attente", "refuse"):
            return "acces_refuse"
        seance = s.get(Seance, seance_id)
        if seance is None or u.id not in {e.id for e in deroulement.etudiants(s, seance_id)}:
            return "seance_introuvable"
        if seance.statut != "en_cours":
            return "seance_fermee"
        return u.id, instants_verification(seance)


def _signal(seance_id: int, etudiant_id: int, visible: bool) -> bool:
    """Enregistre le signal ; False si la séance n'est plus en cours."""
    with Session(db.engine) as s:
        seance = s.get(Seance, seance_id)
        if seance is None or seance.statut != "en_cours":
            return False
        s.add(Heartbeat(seance_id=seance_id, etudiant_id=etudiant_id,
                        horodatage=horloge.maintenant(), visible=visible))  # fmt: skip
        s.commit()
        return True


def _verifier(seance_id: int, etudiant_id: int) -> int:
    with Session(db.engine) as s:
        c = CheckIn(seance_id=seance_id, etudiant_id=etudiant_id, envoye_a=horloge.maintenant())
        s.add(c)
        s.commit()
        return c.id


def _repondre(check_id: int, etudiant_id: int) -> None:
    with Session(db.engine) as s:
        c = s.get(CheckIn, check_id)
        if c and c.etudiant_id == etudiant_id and c.repondu_a is None:
            c.repondu_a = horloge.maintenant()
            s.commit()


@router.websocket("/ws/seances/{seance_id}")
async def salle(ws: WebSocket, seance_id: int) -> None:
    await ws.accept()
    try:
        message = await asyncio.wait_for(ws.receive_json(), DELAI_AUTH)
    except (TimeoutError, ValueError, WebSocketDisconnect):
        await ws.close(code=4401)
        return
    admis = _admis(message.get("jeton") if isinstance(message, dict) else None, seance_id)
    if isinstance(admis, str):
        await ws.send_json({"type": "erreur", "code": admis})
        await ws.close(code=4401 if admis == "non_authentifie" else 4403)
        return
    etudiant_id, instants = admis
    a_venir = [t for t in instants if t > horloge.maintenant()]
    await ws.send_json({"type": "bienvenue"})
    dernier: datetime | None = None
    try:
        while True:
            attente = None
            if a_venir:
                attente = max((a_venir[0] - horloge.maintenant()).total_seconds(), 0)
            try:
                message = await asyncio.wait_for(ws.receive_json(), attente)
            except TimeoutError:
                a_venir.pop(0)
                check_id = _verifier(seance_id, etudiant_id)
                await ws.send_json({"type": "je_suis_la", "id": check_id, "delai": 60})
                continue
            if not isinstance(message, dict):
                continue
            if message.get("type") == "signal":
                maintenant = horloge.maintenant()
                if not dernier or maintenant - dernier >= SIGNAL_MIN:
                    if not _signal(seance_id, etudiant_id, message.get("visible") is not False):
                        await ws.send_json({"type": "fin"})
                        await ws.close()
                        return
                    dernier = maintenant
                await ws.send_json({"type": "recu"})
            elif message.get("type") == "comprehension":
                if comprehension.voter(
                    seance_id, etudiant_id, message.get("niveau"), horloge.maintenant()
                ):
                    await ws.send_json({"type": "recu"})
            elif message.get("type") == "present" and isinstance(message.get("id"), int):
                _repondre(message["id"], etudiant_id)
    except (WebSocketDisconnect, ValueError):
        return
