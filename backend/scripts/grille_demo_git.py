"""Fichier de démonstration : grille du département GIT (GL et RT), recopiée du PDF de l'ENSPD.

Source : docs/referentiel/grilles-enseignements-enspd.pdf (GL p. 60 à 65, RT p. 66 à 71).
Recopie fidèle, anomalies comprises : rien n'est corrigé ici (CLAUDE.md, règle 12). Les
intitulés abîmés par la conversion du PDF (« PARTPEELLES », « STATPEQUE »…) sont laissés tels
quels ; None = valeur absente du PDF. L'écran de la grille doit signaler chaque anomalie.

    uv run python scripts/grille_demo_git.py   # écrit docs/referentiel/grille-demo-git.xlsx
"""

from pathlib import Path

from openpyxl import Workbook

ENTETE = [
    "Département", "Filière", "Niveau", "Semestre", "Centre d'intérêt", "Code UE", "Intitulé UE",
    "Crédits UE", "Code EC", "Intitulé EC", "CM", "TD", "TP", "TPE", "TH", "Crédits EC",
]  # fmt: skip

SHG = "SCIENCES HUMAINES ET DE GESTION"

# (semestre, centre d'intérêt, code UE, intitulé UE, crédits UE,
#  [(code EC, intitulé EC, CM, TD, TP, TPE, TH, crédits EC), ...])
GL = [
    # p. 60 — semestre 5
    (5, "SCIENCES HUMAINES ET MATHS", "EPD-TCO-301", "MATHEMATIQUES POUR INGENIEUR", 4, [
        ("EPD-TCO-3011", "ANALYSE NUMERIQUE", 16, 6, 4, 4, 30, 2),
        ("EPD-TCO-3012", "EQUATION AUX DERIVEES PARTPEELLES", 16, 6, 4, 4, 30, 2),
    ]),
    (5, "SCIENCES HUMAINES ET MATHS", "EPD-TCO-311", "COMMUNICATION ET DEVELOPPEMENT DURABLE", 4, [
        ("EPD-TCO-3111", "TECHNIQUES COMMUNICATION", 8, 3, 2, 2, 15, 1),
        ("EPD-TCO-3112", "EDUCATION PHYSIQUE ET SPORTPEVE", 8, 3, 2, 2, 15, 1),
        ("EPD-TCO-3113", "QHSE", 16, 6, 4, 4, 30, 2),
    ]),
    (5, "METIERS", "EPD-GIT-301", "RESEAUX ET LOGIQUE", 9, [
        ("EPD-GIT-3011", "RESEAUX LAN", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-3012", "LOGIQUE ET STRUCTURES DISCRETES", 25, 10, 6, 4, None, 3),
        ("EPD-GIT-3013", "RECHERCHE OPERATIONNELLE", 25, 16, 0, 4, 45, 3),
    ]),
    (5, "METIERS", "EPD-GIT 309", "SI ET JEE", 7, [
        ("EPD-GIT-3021", "CONCEPTS GENERAUX DES SYSTÈMES D'INFORMATION", 35, 6, 0, 4, 45, 3),
        ("EPD-GIT-3091", "PROGRAMMATION JEE", 30, 10, 16, 4, 60, 4),
    ]),
    (5, "METIERS", "EPD-GIT-303", "PROGRAMMATION WEB I", 6, [
        ("EPD-GIT-3031", "PROGRAMMATION POUR BASES DE DONNEES (LANGAGE SQL)", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-3032", "DEVELOPPEMENT WEB STATPEQUE", 25, 6, 10, 4, 45, 3),
    ]),
    # p. 61 — semestre 6
    (6, "METIERS", "EPD-GIT-304", "IT ENGINNERING ET TPEC", 6, [
        ("EPD-GIT-3041", "IT ENGINNERING", 30, 10, 0, 5, 45, 3),
        ("EPD-GIT-3042", "THEORIE DE L'INFORMATION ET DU CODAGE", 30, 10, 0, 5, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT-305", "ACSI/RSMM", 6, [
        ("EPD-GIT-3051", "ANALYSE ET CONCEPTION DES SYSTEMES D'INFORMATION (MERISE)",
         25, 10, 6, 4, 45, 3),
        ("EPD-GIT-3052", "RESEAUX SOCIAUX ET MEDIA DE MASSE", 30, 10, 0, 5, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT-306", "RESEAUX ET SYSTEMES", 6, [
        ("EPD-GIT-3061", "RESEAUX WAN", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-3062", "SYSTEMES D'EXPLOITATION", 25, 6, 10, 4, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT-307", "MODELISATION UML & POO", 6, [
        ("EPD-GIT-3071", "MODELISATION UML", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-3072", "PROGRAMMATION ORIENTE OBJET (C++ & JAVA)", 25, 6, 10, 4, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT-308", "PROGLOG ET PROJET TUTORE", 6, [
        ("EPD-GIT-3081", "PROGRAMMATION LOGIQUE", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-3082", "PROJET TUTORE", 0, 35, 8, 2, 45, 3),
    ]),
    # p. 62 — semestre 7
    (7, SHG, "EPD-TC0-401", "ECONOMIE ET FINANCE", 6, [
        ("EPD-TC0-4011", "ECONOMIE INDUSTRIELLE", 25, 15, 0, 5, 45, 3),
        ("EPD-TC0-4012", "ANALYSE FINANCIERE", 25, 15, 0, 5, 45, 3),
    ]),
    (7, "METIERS", "EPD-GIT-411", "SI ET CRYPTOGRAPHIE", 6, [
        ("EPD-GIT-4111", "NORMES ET METHODES DE SECURITE DES SYSTEMES D'INFORMATION",
         20, 6, 0, 4, 30, 2),
        ("EPD-GIT-4112", "CRYPTOGRAPHIE ET APPLICATION", 20, 5, 5, 0, 30, 2),
        ("EPD-GIT-4113", "METHODE AGILES", 20, 6, 0, 4, 30, 2),
    ]),
    (7, "METIERS", "EPD-GIT-412", "BIG DATA ET INGENIERIE LOGICIELLE", 6, [
        ("EPD-GIT-4031", "ARCHITECTURES BIG DATA", 25, 5, 13, 2, 45, None),
        ("EPD-GIT-4121", "INGENIERIE ET CONCEPTION LOGICIELLE", 25, 6, 5, 4, 45, 3),
    ]),
    (7, "METIERS", "EPD-GIT-404", "BDA ET EIL", 6, [
        ("EPD-GIT-4042", "BASE DE DONNEES AVANCEES (ORACLE)", 25, 10, 13, 2, 45, 3),
        ("EPD-GIT-4043", "ERGONOMIES DES INTERFACES LOGICIELLES", 25, 15, 0, 5, 45, 3),
    ]),
    (7, "METIERS", "EPD-GIT-412", "SECURITE LOGICIELLE ET RESEAU", 6, [
        ("EPD-GIT-4121", "TEST ET VALIDATION DE LA SECURITE LOGICIELLE", 25, 5, 13, 2, 45, 3),
        ("EPD-GIT-4122", "SECURITE DES SYSTEMES RESEAUX (IDS/IPS ET FIREWALL)",
         25, 5, 13, 2, 45, 3),
    ]),
    # p. 63 — semestre 8 (la ligne de totaux du PDF ne correspond pas à ses EC pour CM, TD, TP)
    (8, SHG, "EPD-GIT-406", "DROIT ET HUMANITE", 6, [
        ("EPD-HSE-4021", "ERGONOMIE", 16, 4, 6, 4, 30, 2),
        ("EPD-HSE-4022", "THEORIE DE LA DECISION", 16, 4, 6, 4, 30, 2),
        ("EPD-GIT-4061", "DROIT POUR INGENIEUR", 16, 4, 6, 4, 30, 2),
    ]),
    (8, "METIERS", "EPD-GIT-407", "PROGRAMMATION WEB 2", 6, [
        ("EPD-GIT-4071", "THEORIE DE LANGAGES ET COMPILATION", 16, 4, 6, 4, 30, 2),
        ("EPD-GIT-4072", "DEVELOPPEMENT WEB DYNAMIQUE", 25, 10, 21, 4, 60, 4),
    ]),
    (8, "METIERS", "EPD-GIT-408", "CYBERCRIMINALITÉ ET INVESTIGATION", 6, [
        ("EPD-GIT-4081", "NOTION DE CYBERCRIMINALITÉ ET CYBERSECURITE", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-4082", "INVESTPEGATION NUMÉRIQUE (ANALYSE FORENSIQUE)", 25, 6, 10, 4, 45, 3),
    ]),
    (8, "METIERS", "EPD-GIT-413", "XML ET SGBD", 6, [
        ("EPD-GIT-4101", "OPTPEMISATION DES SGBD", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-4131", "INTRODUCTION AUX LANGAGES XML", 25, 6, 10, 4, 45, 3),
    ]),
    (8, "METIERS", "EPD-GIT-414", "PROGRAMMATION SYSTEME ET C#", 6, [
        ("EPD-GIT-4141", "PROGRAMMATION SYSTEME", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-4142", "PROGRAMMATION C#", 25, 6, 10, 4, 45, 3),
    ]),
    # p. 64 — semestre 9
    (9, "SCIENCES HUMAINE ET DE GESTION", "EPD-HSE-501", "HUMANITE ET OS", 6, [
        ("EPD-HSE-5011", "CONCEPTION DES SYSTEMES D'EXPLOITATION", 16, 6, 4, 4, 30, 2),
        ("EPD-HSE-5012", "ETHIQUE PROFESSIONNELLE", 16, 6, 4, 4, 30, 2),
        ("EPD-HSE-5013", "STRATEGIE DE CREATION D'ENTREPRISE", 16, 6, 4, 4, 30, 2),
    ]),
    (9, "METIER", "EPD-GIT-508", "SI ET SECURITE", 6, [
        ("EPD-GIT-5081", "INGENIERIE DES MODELES", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-5012", "SECURITE DES SYSTÈMES D'INFORMATION D'ENTREPRISE", 25, 6, 10, 4, 45, 3),
    ]),
    (9, "METIER", "EPD-GIT-509", "OBJETS CONNECTES ET TACNOLOGIES WEB", 6, [
        ("EPD-GIT-5091", "TECHNOLOGIES WEB ET APPLICATIONS", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-5092", "ARCHITECTURE LOGICIELLE ET OBJETS REPARTIS", 25, 6, 10, 4, 45, 3),
    ]),
    (9, "METIER", "EPD-GIT-510", "DÉVELOPPEMENT MOBILE ET CLOUD", 6, [
        ("EPD-GIT-5031", "SYSTÈMES À LARGE ÉCHELLE ET CLOUD COMPUTPENG", 25, 10, 5, 5, 45, 3),
        ("EPD-GIT-5101", "ATELIER DE DÉVELOPPEMENT MOBILE", 25, 10, 5, 5, 45, 3),
    ]),
    (9, "METIER", "EPD-GIT-504", "IA ET GESTION DES PROJETS DE GL", 6, [
        ("EPD-GIT-5041", "INTELLIGENECE ARTPEFICIELLE ET SYSTEMES EXPERTS", 25, 10, 5, 5, 45, 3),
        ("EPD-GIT-5052", "GESTION DES PROJETS DE GENIE LOGICIEL", 25, 5, 10, 5, 45, 3),
    ]),
    # p. 65 — semestre 10
    (10, SHG, "EPD-TCO-502", "METHODOLOGIE DE LA REDACTION ET TALK", 3, [
        ("EPD-TCO-5021", "METHODOLOGIE DE LA REDACTION", 15, 6, 0, 9, 30, 2),
        ("EPD-TCO-5022", "ENGLISH TALK", 3, 9, 0, 3, 15, 1),
    ]),
    (10, "METIERS", "EPD-TCO-512", "PROJET PRE INGENIEUR III, MÉMOIRE", 15, [
        ("EPD-TCO-5221", "MÉMOIRE", 0, 0, 0, 225, 225, 15),
    ]),
    (10, "METIERS", "EPD-TCO-522", "STAGE PRE INGENIEUR", 12, [
        ("EPD-TCO-5121", "STAGE PRE INGENIEUR", 0, 0, 0, 180, 180, 12),
    ]),
]  # fmt: skip

FILIERES = {"GL": GL}


def lignes() -> list[list]:
    sortie = []
    for filiere, grille in FILIERES.items():
        for semestre, centre, code_ue, intitule_ue, credits_ue, ecs in grille:
            for ec in ecs:
                sortie.append(
                    [
                        "GIT",
                        filiere,
                        (semestre + 1) // 2,
                        semestre,
                        centre,
                        code_ue,
                        intitule_ue,
                        credits_ue,
                        *ec,
                    ]  # fmt: skip
                )
    return sortie


def main() -> None:
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Grille GIT"
    feuille.append(ENTETE)
    for ligne in lignes():
        feuille.append(ligne)
    sortie = Path(__file__).resolve().parents[2] / "docs" / "referentiel" / "grille-demo-git.xlsx"
    classeur.save(sortie)
    print(f"{len(lignes())} lignes écrites dans {sortie}")


if __name__ == "__main__":
    main()
