"""Fichier de démonstration : grille du département GIT (GL et RT), recopiée du PDF de l'ENSPD.

Source : docs/referentiel/grilles-enseignements-enspd.pdf (GL p. 60 à 65, RT p. 66 à 71).
Recopie fidèle, anomalies comprises : rien n'est corrigé ici (CLAUDE.md, règle 12), sauf
décision explicite de Boris notée sur la ligne concernée. Les
intitulés abîmés par la conversion du PDF (« PARTPEELLES », « STATPEQUE »…) sont laissés tels
quels ; None = valeur absente du PDF. L'écran de la grille doit signaler chaque anomalie.

    uv run python scripts/grille_demo_git.py
    # écrit docs/referentiel/grille-demo-git-brute.xlsx (recopie) et grille-demo-git.xlsx (conforme)
"""

import re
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

RT = [
    # p. 66 — semestre 5
    (5, "SCIENCES HUMAINES ET MATHS", "EPD-TCO-301", "MATHEMATIQUES POUR INGENIEUR", 4, [
        ("EPD-TCO-3011", "ANALYSE NUMERIQUE", 16, 6, 4, 4, 30, 2),
        ("EPD-TCO-3012", "EQUATION AUX DERIVEES PARTPEELLES", 16, 6, 4, 4, 30, 2),
    ]),
    (5, "SCIENCES HUMAINES ET MATHS", "EPD-TCO-311", "COMMUNICATION ET DEVELOPPEMENT DURABLE", 4, [
        ("EPD-TCO-3111", "TECHNIQUES DE COMMUNICATION", 8, 3, 2, 2, 15, 1),
        ("EPD-TCO-3112", "SPORT", 8, 3, 2, 2, 15, 1),
        ("EPD-TCO-3113", "QHSE", 16, 6, 4, 4, 30, 2),
    ]),
    (5, "METIERS", "EPD-GIT-309", "ELECTRONIQUE", 6, [
        ("EPD-GIT-3091", "ELECTRONIQUE DES COMPOSANTS", 25, 16, 0, 4, 45, 3),
        ("EPD-GIT-3092", "ELECTRONIQUE ET SYSTEMES DES TELECOMMUNICATIONS", 25, 16, 0, 4, 45, 3),
    ]),
    (5, "METIERS", "EPD-GIT-310", "RESEAUX ET RO", 6, [
        ("EPD-GIT-3011", "RESEAUX LAN", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-3013", "RECHERCHE OPERATIONNELLE", 25, 16, 0, 4, 45, 3),
    ]),
    # PDF : 6 crédits (UE du semestre à 32) ; ramené à ses EC, 30 au plus (Boris, 14/12/2026).
    (5, "METIERS", "EPD-GIT-311", "TELEPHONIE ET CIRCUIT", 5, [
        ("EPD-GIT- 3111", "TELEPHONIE ET COMMUTATION", 25, 10, 6, 4, 45, 3),
        ("EPD-GIT- 3112", "CIRCUITS NUMERIQUES", 16, 6, 4, 4, 30, 2),
    ]),
    # PDF : 6 crédits (UE du semestre à 32) ; ramené à ses EC, 30 au plus (Boris, 14/12/2026).
    (5, "METIERS", "EPD-GIT-312", "CIRCUITS ET THEORIE DES CHAMPS", 5, [
        ("EPD-GIT- 3121", "THEORIE DES CHAMPS ET PHYSIQUES DES ONDES", 25, 10, 6, 4, 45, 3),
        # PDF : 3 crédits, semestre à 31. Boris (14/12/2026) : 30 crédits au plus, le surplus
        # est retiré ; retiré ici, seul EC de 30 h à 3 crédits de la grille.
        ("EPD-GIT- 3122", "REALISATION DES CIRCUITS INTEGRES", 16, 6, 4, 4, 30, 2),
    ]),
    # p. 67 — semestre 6 (la ligne de totaux du PDF donne TPE 25 pour 63 dans ses EC)
    (6, "METIERS", "EPD-GIT-304", "IT ENGINNERING ET TIC", 6, [
        ("EPD-GIT-3041", "IT ENGINNERING", 30, 10, 0, 5, 45, 3),
        ("EPD-GIT-3042", "THEORIE DE L'INFORMATION ET DU CODAGE", 30, 10, 0, 5, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT 312", "ASSERVISSEMENT ET ELECTRONIQUE", 6, [
        ("EPD-GIT 3121", "SIGNAUX et SYSTEMES ASSERVIS", 30, 11, 0, 4, 45, 3),
        ("EPD-GIT 3122", "ELECTRONIQUE DES CIRCUITS ACTIFS ET FONCTIONS", 30, 11, 0, 4, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT-313", "RESEAUX ET SET", 6, [
        ("EPD-GIT-3061", "RESEAUX WAN", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-3131", "SYSTÈMES D'ENERGIE POUR TELECOMS", 30, 11, 0, 4, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT-314", "ANTENNE ET TV", 6, [
        ("EPD-GIT-3141", "EMETTEURS RECEPTEURS", 30, 11, 0, 4, 45, 3),
        ("EPD-GIT-3142", "PRODUCTION TV", 30, 11, 0, 4, 45, 3),
    ]),
    (6, "METIERS", "EPD-GIT-315", "PROCESSUS STOCAHSTPEQUES ET PROJET TUTORE", 6, [
        ("EPD-GIT-3151", "PROCESSUS STOCAHSTIQUES", 30, 11, 0, 4, 45, 3),
        ("EPD-GIT-3081", "PROJET TUTORE", 0, 10, 10, 25, 45, 3),
    ]),
    # p. 68 — semestre 7
    (7, SHG, "EPD-TCO-401", "ECONOMIE ET FINANCE", 6, [
        ("EPD-TCO-4011", "ECONOMIE INDUSTRIELLE", 25, 15, 0, 5, 45, 3),
        ("EPD-TCO-4012", "ANALYSE FINANCIERE", 25, 15, 0, 5, 45, 3),
    ]),
    (7, "METIERS", "EPD-GIT-415", "INGENIERIE RESEAU", 6, [
        ("EPD-GIT-4151", "ALGORITHME ET PROTOCOLE DE ROUTAGE", 25, 5, 10, 5, 45, 3),
        ("EPD-GIT-4152", "INGENIERIE DU TRAFIC", 25, 5, 10, 5, 45, 3),
    ]),
    (7, "METIERS", "EPD-GIT-416", "TECHNIQUE DE TRAITEMENT DU SIGNAL", 6, [
        ("EPD-GIT-4161", "TRAITEMENT ANALOGIQUE DU SIGNAL", 25, 5, 10, 5, 45, 3),
        ("EPD-GIT-4162", "PROCESSEUR DE TRAITEMENT DU SIGNAL-DSP", 25, 5, 10, 5, 45, 3),
    ]),
    (7, "METIERS", "EPD-GIT-417", "PROPAGATION ET ELECTROMAG", 6, [
        ("EPD-GIT-4171", "METHODES NUMERIQUES APPLIQUEES A L'ELECTROMAGNETISME",
         16, 4, 7, 3, 30, 2),
        ("EPD-GIT-4172", "COMPATIBILITE ELECTROMAGNETIQUE (CEM)", 16, 4, 7, 3, 30, 2),
        ("EPD-GIT-4173", "PROPAGATION HERZTIENNE", 16, 4, 7, 3, 30, 2),
    ]),
    (7, "METIERS", "EPD-GIT- 418", "RESEAUX MOBILES ET COMMUNICATION", 6, [
        ("EPD-GIT- 4181", "SYSTÈMES DE COMMUNICATION OPTIQUE", 25, 5, 10, 5, 45, 3),
        ("EPD-GIT- 4182", "RÉSEAUX MOBILES ET RÉSEAUX SANS FILS", 25, 5, 10, 5, 45, 3),
    ]),
    # p. 69 — semestre 8
    (8, "SCIENCES HUMAINE DE GESTION", "EPD-GIT-406", "DROIT ET HUMANITE", 6, [
        ("EPD-HSE-4021", "ERGONOMIE", 16, 4, 6, 4, 30, 2),
        ("EPD-HSE-4022", "THEORIE DE LA DECISION", 16, 4, 6, 4, 30, 2),
        ("EPD-GIT-4061", "DROIT POUR INGENIEUR", 16, 4, 6, 4, 30, 2),
    ]),
    (8, "METIERS", "EPD-GIT-419", "ANTENNES ET THEORIE", 6, [
        ("EPD-GIT-4191", "ANTENNES", 30, 12, 0, 3, 45, 3),
        ("EPD-GIT-4192", "THEORIE DES GRAPHES ET RESEAUX", 30, 12, 0, 3, 45, 3),
    ]),
    (8, "METIERS", "EPD-GIT-420", "CIRCUITS ET TELECOMS", 6, [
        ("EPD-GIT-4201", "SYSTÈME DE TELECOMMUNICATION PAR SATELLITE", 30, 12, 0, 3, 45, 3),
        ("EPD-GIT-4202", "CONCEPTIONS DES CIRCUITS RF ET MICRO-ONDES", 25, 6, 10, 4, 45, 3),
    ]),
    (8, "METIERS", "EPD-GIT-421", "GESTION DES RESEAUX", 6, [
        ("EPD-GIT-4211", "RADIO-NAVIGATION ET RADAR, SONAR", 30, 12, 0, 3, 45, 3),
        ("EPD-GIT-4212", "ADMINISTRATION ET SUPERVISION RÉSEAUX", 25, 6, 10, 4, 45, 3),
    ]),
    (8, "METIERS", "EPD-GIT-422", "INGENIERIE NUMERIQUE DU SIGNAL", 6, [
        ("EPD-GIT-4221", "TRANSMISSION NUMERIQUE", 25, 6, 10, 4, 45, 3),
        ("EPD-GIT-4222", "TRAITEMENT NUMERIQUE DU SIGNAL", 25, 6, 10, 4, 45, 3),
    ]),
    # p. 70 — semestre 9
    (9, "SCIENCES HUMAINE ET DE GESTION", "EPD-HSE-501", "HUMANITE", 4, [
        ("EPD-HSE-5011", "ETHIQUE PROFESSIONNELLE", 16, 6, 4, 4, 30, 2),
        ("EPD-HSE-5012", "STRATEGIE DE CREATION D'ENTREPRISE", 16, 6, 4, 4, 30, 2),
    ]),
    (9, "METIERS", "EPD-GIT-511", "OBJETS CONNECTES", 4, [
        ("EPD-GIT-5111", "INTERNET DES OBJETS", 16, 4, 7, 3, 30, 2),
        ("EPD-GIT-5111", "RESEAUX DE CAPTEURS ET APPLICATIONS", 16, 4, 7, 3, 30, 2),
    ]),
    (9, "METIERS", "EPD-GIT-512", "TELEDETECTION ET VOIP", 5, [
        ("EPD-GIT-5121", "TÉLÉDÉTECTION ET ACQUISITION D'IMAGES ET TRAITEMENT + SIG",
         25, 6, 10, 4, 45, 3),
        ("EPD-GIT-5122", "TECHNOLOGIES VOIP", 16, 4, 8, 2, 30, 2),
    ]),
    (9, "METIERS", "EPD-GIT-513", "RESEAUX ET EVALUATION", 5, [
        ("EPD-GIT-5131", "PLANIFICATION ET DIMENSIONNEMENT DES RÉSEAUX MOBILES",
         16, 4, 7, 3, 30, 2),
        ("EPD-GIT-5132", "EVALUATION DES PERFORMANCES", 25, 6, 10, 4, 45, 3),
    ]),
    (9, "METIERS", "EPD-GIT-514", "SECURITE ET CLOUD", 6, [
        ("EPD-GIT-5031", "SYSTÈMES À LARGE ÉCHELLE ET CLOUD COMPUTPENG", 25, 10, 5, 5, 45, 3),
        ("EPD-GIT-5141", "SECURITE DES RESEAUX MOBILES", 25, 10, 5, 5, 45, 3),
    ]),
    (9, "METIERS", "EPD-GIT-515", "IA ET GPRT", 6, [
        ("EPD-GIT-5041", "INTELLIGENECE ARTPEFICIELLE ET SYSTEMES EXPERTS", 25, 10, 5, 5, 45, 3),
        ("EPD-GIT-515", "GESTION DES PROJETS DE RESEAUX ET TELECOMMUNICATIONS",
         25, 10, 5, 5, 45, 3),
    ]),
    # p. 71 — semestre 10 (en-tête « Sécurité des systèmes d'information » dans le PDF)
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

FILIERES = {"GL": GL, "RT": RT}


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


CHAMPS = [
    "departement", "filiere", "niveau", "semestre", "centre_interet", "code_ue", "intitule_ue",
    "credits_ue", "code_ec", "intitule_ec", "cm", "td", "tp", "tpe", "th", "credits_ec",
]  # fmt: skip


def conforme() -> list[list]:
    """Grille corrigée pour être publiable : décision de Boris du 14/12/2026, « diminue soit le
    crédit, soit la matière pour que ce soit conforme ». Chaque correction est écrite ci-dessous ;
    les fautes de frappe évidentes (espace, zéro pour O) sont redressées, les conflits de code
    sont résolus en retirant la matière et en diminuant les crédits de son UE."""
    rows = [dict(zip(CHAMPS, x, strict=True)) for x in lignes()]

    def choisir(filiere: str, **cle) -> list[dict]:
        trouves = [
            r for r in rows if r["filiere"] == filiere and all(r[k] == v for k, v in cle.items())
        ]
        assert trouves, (filiere, cle)  # une correction qui ne s'applique plus doit casser
        return trouves

    def corriger(filiere: str, cle: dict, **champs) -> None:
        for r in choisir(filiere, **cle):
            r.update(champs)

    def retirer(filiere: str, **cle) -> None:
        for r in choisir(filiere, **cle):
            rows.remove(r)

    # Fautes de frappe : « EPD-GIT 309 », « EPD-GIT- 3111 » (espaces), « EPD-TC0 » (zéro).
    for r in rows:
        for champ in ("code_ue", "code_ec"):
            r[champ] = re.sub(r"-? ", "-", r[champ]).replace("EPD-TC0", "EPD-TCO")

    # GL
    corriger("GL", {"code_ec": "EPD-GIT-3012"}, th=45)  # TH absent : CM+TD+TP+TPE = 45
    corriger("GL", {"code_ec": "EPD-GIT-4031"}, credits_ec=3)  # absents : UE de 6, l'autre EC a 3
    corriger("GL", {"code_ec": "EPD-GIT-4121", "intitule_ue": "BIG DATA ET INGENIERIE LOGICIELLE"},
             th=40)  # TH 45 pour 40 h : diminué à la somme  # fmt: skip
    corriger("GL", {"code_ec": "EPD-GIT-4042"}, td=5)  # 50 h pour un TH de 45 : TD 10 diminué à 5
    # Code d'UE EPD-GIT-412 et d'EC EPD-GIT-4121 déjà pris au même semestre : UE retirée.
    retirer("GL", code_ue="EPD-GIT-412", intitule_ue="SECURITE LOGICIELLE ET RESEAU")

    # RT : même EC que GL sous un autre intitulé ou un code décalé, aligné sur GL (mutualisé).
    corriger("RT", {"code_ec": "EPD-TCO-3111"}, intitule_ec="TECHNIQUES COMMUNICATION")
    corriger("RT", {"code_ec": "EPD-TCO-3112"}, intitule_ec="EDUCATION PHYSIQUE ET SPORTPEVE")
    corriger("RT", {"code_ec": "EPD-HSE-5012"}, code_ec="EPD-HSE-5013")  # stratégie d'entreprise
    corriger("RT", {"code_ec": "EPD-HSE-5011"}, code_ec="EPD-HSE-5012")  # éthique professionnelle
    # RT : matière dont le code désigne déjà autre chose, retirée ; crédits de l'UE diminués.
    retirer("RT", code_ec="EPD-GIT-3091", intitule_ec="ELECTRONIQUE DES COMPOSANTS")
    corriger("RT", {"code_ue": "EPD-GIT-309"}, credits_ue=3)
    retirer("RT", code_ec="EPD-GIT-3081", intitule_ec="PROJET TUTORE")
    corriger("RT", {"code_ue": "EPD-GIT-315"}, credits_ue=3)
    retirer("RT", code_ec="EPD-GIT-5111", intitule_ec="RESEAUX DE CAPTEURS ET APPLICATIONS")
    corriger("RT", {"code_ue": "EPD-GIT-511"}, credits_ue=2)
    retirer("RT", code_ec="EPD-GIT-515")  # code d'UE utilisé comme code d'EC
    corriger("RT", {"code_ue": "EPD-GIT-515"}, credits_ue=3)
    # S6 : UE « EPD-GIT 312 » = code de l'UE EPD-GIT-312 du S5, EC 3121 et 3122 aussi : retirée.
    retirer("RT", code_ue="EPD-GIT-312", intitule_ue="ASSERVISSEMENT ET ELECTRONIQUE")
    return [[r[c] for c in CHAMPS] for r in rows]


def ecrire(nom: str, contenu: list[list]) -> None:
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Grille GIT"
    feuille.append(ENTETE)
    for ligne in contenu:
        feuille.append(ligne)
    sortie = Path(__file__).resolve().parents[2] / "docs" / "referentiel" / nom
    classeur.save(sortie)
    print(f"{len(contenu)} lignes écrites dans {sortie}")


def main() -> None:
    ecrire("grille-demo-git-brute.xlsx", lignes())  # recopie du PDF, anomalies comprises
    ecrire("grille-demo-git.xlsx", conforme())  # publiable


if __name__ == "__main__":
    main()
