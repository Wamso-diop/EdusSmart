"""Grille du tronc commun (département ESTB, niveaux 1 et 2), recopiée du PDF de l'ENSPD.

Source : docs/referentiel/grilles-enseignements-enspd.pdf, « 9) Département tronc commun »,
p. 118 à 121 (S1, S2, S3, et S4 titré « Enseignements scientifiques et technologique de base »).
Recopie fidèle, anomalies comprises (CLAUDE.md, règle 12) ; la version conforme applique la
décision de Boris du 14/12/2026 (fautes de frappe redressées, matière incomplète retirée).
None = valeur absente du PDF.

    uv run python scripts/grille_demo_tc.py
    # écrit docs/referentiel/grille-demo-tc-brute.xlsx (recopie) et grille-demo-tc.xlsx (conforme)
"""

from grille_demo_git import CHAMPS, ecrire

MSP = "Mathématiques et Sciences Physiques"
TDI = "Techniques de l’Ingénieur"
SHS = "Sciences Humaines et Sociales"

# (semestre, centre d'intérêt, code UE, intitulé UE, crédits UE,
#  [(code EC, intitulé EC, CM, TD, TP, TPE, TH, crédits EC), ...])
TC = [
    # p. 118 — niveau I, semestre 1
    (1, MSP, "EPD-TCO-101", "Mathématiques 1", 5, [
        ("EPD-TCO-1011", "ANALYSE REELLE 1", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1012", "ALGEBRE GENERALE", 18, 9, 12, 6, 45, 3),
    ]),
    (1, MSP, "EPD-TCO-111", "Physique 1", 6, [
        ("EPD-TCO-1111", "MECANIQUE DU POINT", 18, 9, 12, 6, 45, 3),
        ("EPD-TCO-1112", "OPTIQUE GEOMETRIQUE ET ONDULATOIRE", 18, 9, 12, 6, 45, 3),
    ]),
    (1, MSP, "EPD-TCO-121", "Physique 2", 5, [
        ("EPD-TCO-1211", "ELECTROSTATIQUE ET MAGNETOSTATIQUE", 18, 9, 12, 6, 45, 3),
        ("EPD-TCO-1212", "CHIMIE POUR INGENIEUR 1 : ATOMISTIQUE ET LIAISON CHIMIQUE",
         12, 5, 9, 4, 30, 2),
    ]),
    (1, TDI, "EPD-TCO-131", "Technologie 1", 5, [
        ("EPD-TCO-1311", "GEOMETRIE DESCRIPTIVE", 18, 9, 12, 6, 45, 3),
        ("EPD-TCO-1312", "INTRODUCTION A L’ALGORITHMIQUE", 12, 5, 9, 4, 30, 2),
    ]),
    (1, SHS, "EPD-TCO-141", "Ethique et Droit 1", 3, [
        ("EPD-TCO-1411", "ETHIQUE ET MORALE", 8, 2, 3, 2, 15, 1),
        ("EPD-TCO-1412", "DROIT ET ENTREPRISE", 12, 5, 9, 4, 30, 2),
    ]),
    (1, SHS, "EPD-TCO-151", "Langue et communication", 6, [
        ("EPD-TCO-1511", "LANGUE ANGLAISE 1", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1512", "LANGUE FRANÇAISE 1", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1513", "COMMUNICATION ET MEDIAS", 12, 5, 9, 4, 30, 2),
    ]),
    # p. 119 — niveau I, semestre 2
    (2, MSP, "EPD-TCO-102", "Mathématiques 2", 5, [
        ("EPD-TCO-1021", "ANALYSE REELLE 2", 18, 9, 12, 6, 45, 3),
        ("EPD-TCO-1022", "ALGEBRE LINEAIRE 1", 12, 5, 9, 4, 30, 2),
    ]),
    (2, MSP, "EPD-TCO-112", "Mathématiques 3", 5, [
        ("EPD-TCO-1121", "PROBABILITES ET STATISTIQUE POUR L’INGENIEUR", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1122", "INTRODUCTION A LA PROGRAMMATION", 18, 9, 12, 6, 45, 3),
    ]),
    (2, MSP, "EPD-TCO-122", "Physique 3", 4, [
        ("EPD-TCO-1221", "CHIMIE POUR INGENIEUR 2 : REACTION PHYSICO-CHIMIQUE",
         12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1222", "ELECTROCINETIQUE", 12, 5, 9, 4, 30, 2),
    ]),
    # Code d'UE EPD-TCO-131 : celui de « Technologie 1 » au S1 (anomalie, voir conforme()).
    (2, TDI, "EPD-TCO-131", "Technologie 2", 6, [
        ("EPD-TCO-1321", "MATERIAUX 1", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1322", "MECANIQUE APPLIQUE : STATIQUE", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1323", "INITIATION A LA FABRICATION MULTI-TECHNIQUE 1", 12, 5, 9, 4, 30, 2),
    ]),
    (2, TDI, "EPD-TCO-142", "Technique 1", 6, [
        ("EPD-TCO-1421", "TRAVAUX PRATIQUE 1", 18, 9, 12, 6, 45, 3),
        ("EPD-TCO-1422", "DESSIN TECHNIQUE", 18, 9, 12, 6, 45, 3),
    ]),
    (2, SHS, "EPD-TCO-152", "Performance, Economie", 4, [
        ("EPD-TCO-1521", "ECONOMIE GENERALE POUR L'INGENIEUR", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-1522", "PERFORMANCE SPORTIVE", 12, 5, 9, 4, 30, 2),
    ]),
    # p. 120 — niveau II, semestre 3
    (3, MSP, "EPD-TCO-203", "Mathématiques 4", 4, [
        ("EPD-TCO-2031", "Séries", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-2032", "Algèbre Linéaire 2", 12, 5, 9, 4, 30, 2),
    ]),
    (3, MSP, "EPD-TCO-213", "Physique 4", 6, [
        ("EPD-TCO-2131", "Mécanique du solide", 18, 9, 12, 6, 45, 3),
        ("EPD-TCO-2132", "Thermodynamiques", 18, 9, 12, 6, 45, 3),
    ]),
    (3, MSP, "EPD-TCO-223", "Physique 5", 5, [
        ("EPD-TCO-2231", "Chimie pour Ingénieur 2", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-2232", "Electromagnétisme", 18, 9, 12, 6, 45, 3),
    ]),
    (3, TDI, "EPD-TCO-233", "Technologie 3", 6, [
        ("EPD-TCO-2331", "Dessin Assisté par Ordinateur (DAO)", 18, 9, 12, 6, 45, 3),
        ("EPD-TCO-2332", "Matériaux 2", 18, 9, 12, 6, 45, 3),
    ]),
    (3, TDI, "EPD-TCO-243", "Informatique 2", 6, [
        ("EPD-TCO-2431", "Techniques de Programmation", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-2432", "Bases de Données", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-2433", "Analyse des Données", 12, 5, 9, 4, 30, 2),
    ]),
    (3, SHS, "EPD-TCO-253", "Performance, Ethique et Innovation", 3, [
        ("EPD-TCO-2531", "Sociologie, éthique et innovation Technologique", 12, 5, 9, 4, 30, 2),
        ("EPD-TCO-2532", "Performance sportive", 8, 2, 3, 2, 15, 1),
    ]),
    # p. 121 — niveau II, semestre 4 (codes EPD-ESB)
    (4, MSP, "EPD-ESB-204", "Mathématiques 5", 6, [
        ("EPD-ESB-2041", "Fonctions à plusieurs variables", 18, 9, 12, 6, 45, 3),
        ("EPD-ESB-2042", "Algèbre multilinéaire, courbe et surface", 18, 9, 12, 6, 45, 3),
    ]),
    (4, MSP, "EPD-ESB-214", "Physique 6", 6, [
        ("EPD-ESB-2141", "Introduction à la mécanique vibratoire", 18, 9, 12, 6, 45, 3),
        ("EPD-ESB-2142", "Eléments de base en électronique", 18, 9, 12, 6, 45, 3),
    ]),
    (4, TDI, "EPD-ESB-224", "Informatique 3", 6, [
        ("EPD-ESB-2241", "Introduction aux Outils de Calcul Scientifique", 18, 9, 12, 6, 45, 3),
        ("EPD-ESB-2242", "Initiation à la fabrication multi-technique 2", 18, 9, 12, 6, 45, 3),
    ]),
    (4, SHS, "EPD-ESB-234", "Gestion et Langue", 6, [
        ("EPD-ESB-2341", "Comptabilité et gestion des entreprises", 12, 5, 9, 4, 30, 2),
        ("EPD-ESB-2342", "Langue anglaise 2", 12, 5, 9, 4, 30, 2),
        ("EPD-ESB-2343", "Langue française 2", 12, 5, 9, 4, 30, 2),
    ]),
    (4, SHS, "EPD-ESB-244", "Travaux Pratique et Insertion Socioprofessionnelle", 6, [
        ("EPD-ESB-2441", "Travaux Pratique", 18, 9, 12, 6, 45, 3),
        ("EPD-ESB-2442", "Initiation au projet Tutoré : Résolution de problème en ingénierie",
         18, 9, 12, 6, 45, 3),
        # « 2 mois maximum » à la place des heures, aucun crédit.
        ("EPD-ESB-2443", "Stage technique (obligatoire)", None, None, None, None, None, None),
    ]),
]  # fmt: skip


def lignes() -> list[list]:
    return [
        ["ESTB", "Tronc commun", (semestre + 1) // 2, semestre, centre, code_ue, intitule_ue,
         credits_ue, *ec]
        for semestre, centre, code_ue, intitule_ue, credits_ue, ecs in TC
        for ec in ecs
    ]  # fmt: skip


def conforme() -> list[list]:
    """Publiable. Deux corrections, signalées dans docs/referentiel/anomalies-grille.md :
    l'UE « Technologie 2 » (S2) porte le code EPD-TCO-131 déjà pris par « Technologie 1 » (S1) :
    elle reçoit EPD-TCO-132, la suite des autres UE du S2 (102, 112, 122, 142, 152) ; le stage
    technique, sans heures ni crédits, est retiré (l'UE EPD-ESB-244 garde ses 6 crédits)."""
    rows = [dict(zip(CHAMPS, x, strict=True)) for x in lignes()]
    for r in rows:
        if r["semestre"] == 2 and r["code_ue"] == "EPD-TCO-131":
            r["code_ue"] = "EPD-TCO-132"
    rows = [r for r in rows if r["code_ec"] != "EPD-ESB-2443"]
    return [[r[c] for c in CHAMPS] for r in rows]


def main() -> None:
    ecrire("grille-demo-tc-brute.xlsx", lignes())
    ecrire("grille-demo-tc.xlsx", conforme())


if __name__ == "__main__":
    main()
