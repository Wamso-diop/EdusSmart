"""Comptes de démonstration : un par rôle (développement et tests de bout en bout uniquement).

Usage : uv run python scripts/seed.py --mot-de-passe "..." [--provisoire]
Refusé en production. Sans effet sur un compte qui existe déjà.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlmodel import Session, col, select  # noqa: E402

from app.core import security  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.db import engine  # noqa: E402
from app.models import Filiere, ResponsableFiliere, Role, Utilisateur  # noqa: E402
from app.services.mots_de_passe import erreurs_mot_de_passe  # noqa: E402

# (rôle, matricule, e-mail, prénom, nom) : identifiants « demo » faciles à reconnaître.
COMPTES = [
    ("etudiant", "DEMO-ETU", "etudiant@demo.edusmart", "Aïcha", "Ndjock"),
    ("etudiant", "DEMO-ETU2", "etudiant2@demo.edusmart", "Kevin", "Fotso"),
    ("etudiant", "DEMO-ETU3", "etudiant3@demo.edusmart", "Grâce", "Mvondo"),
    ("etudiant", "DEMO-ETU4", "etudiant4@demo.edusmart", "Yannick", "Essomba"),
    ("delegue", "DEMO-DEL", "delegue@demo.edusmart", "Brice", "Mbarga"),
    ("etudiant", "DEMO-TC1", "tc1@demo.edusmart", "Mireille", "Nkoulou"),
    ("etudiant", "DEMO-TC2", "tc2@demo.edusmart", "Junior", "Abanda"),
    ("enseignant", None, "enseignant@demo.edusmart", "Clarisse", "Ngo Nlend"),
    ("enseignant", None, "enseignant2@demo.edusmart", "Hervé", "Kamga"),
    ("resp_filiere", None, "resp.filiere@demo.edusmart", "Paul", "Ekane"),
    ("chef_departement", None, "chef.departement@demo.edusmart", "Joseph", "Tchakounté"),
    ("scolarite", None, "scolarite@demo.edusmart", "Linda", "Etoa"),
    ("admin", None, "admin@demo.edusmart", "Samuel", "Ewondo"),
]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mot-de-passe", required=True)
    p.add_argument("--provisoire", action="store_true", help="exiger le changement au 1er login")
    args = p.parse_args()

    if get_settings().env == "prod":
        sys.exit("Refusé : pas de comptes de démonstration en production.")
    if erreurs := erreurs_mot_de_passe(args.mot_de_passe):
        sys.exit("Mot de passe refusé : " + " ".join(erreurs))

    with Session(engine) as session:
        roles = {r.code: r for r in session.exec(select(Role)).all()}
        hache = security.hacher(args.mot_de_passe)
        for code, matricule, email, prenom, nom in COMPTES:
            existant = session.exec(select(Utilisateur).where(Utilisateur.email == email)).first()
            if existant:
                if roles[code] not in existant.roles:  # rôle perdu : on le repose
                    existant.roles.append(roles[code])
                    print(f"{code:17} {matricule or email} (rôle reposé)")
                continue
            session.add(
                Utilisateur(
                    matricule=matricule,
                    email=email,
                    nom=nom,
                    prenom=prenom,
                    mot_de_passe_hash=hache,
                    doit_changer_mdp=args.provisoire,
                    roles=[roles[code]],
                )
            )
            print(f"{code:17} {matricule or email}")
        session.commit()

        # Le responsable de démonstration traite les inscriptions de Génie logiciel (GIT).
        resp = session.exec(
            select(Utilisateur).where(Utilisateur.email == "resp.filiere@demo.edusmart")
        ).one()
        gl = session.exec(select(Filiere).where(Filiere.sigle == "GL")).one()
        if not session.get(ResponsableFiliere, (resp.id, gl.id)):
            session.add(ResponsableFiliere(utilisateur_id=resp.id, filiere_id=gl.id))
            session.commit()
            print("resp_filiere      → filière Génie logiciel")

        # Étudiants et délégué de démonstration : Génie logiciel, niveau 3 (programme publié).
        for u in session.exec(
            select(Utilisateur).where(
                col(Utilisateur.matricule).in_(
                    ["DEMO-ETU", "DEMO-ETU2", "DEMO-ETU3", "DEMO-ETU4", "DEMO-DEL"]
                )
            )
        ).all():
            if u.filiere_id is None:
                u.filiere_id, u.niveau = gl.id, 3
                print(f"{u.matricule:17} → Génie logiciel, niveau 3")
        session.commit()

        # Tronc commun (ESTB) : un étudiant de niveau 1, un de niveau 2.
        tc = session.exec(select(Filiere).where(Filiere.nom == "Tronc commun")).one()
        for matricule, niveau in (("DEMO-TC1", 1), ("DEMO-TC2", 2)):
            u = session.exec(select(Utilisateur).where(Utilisateur.matricule == matricule)).one()
            if u.filiere_id is None:
                u.filiere_id, u.niveau = tc.id, niveau
                print(f"{matricule:17} → Tronc commun, niveau {niveau}")
        session.commit()


if __name__ == "__main__":
    main()
