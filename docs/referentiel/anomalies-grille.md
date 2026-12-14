# Anomalies relevées dans la grille des enseignements (PDF de l'ENSPD)

Source : `grilles-enseignements-enspd.pdf` (travaux de juin 2020, 192 pages).
Relevé fait à la lecture, le 14 décembre 2026, avant l'étape 3 (import de la grille).
Rien n'a été corrigé : chaque point est à trancher par la scolarité (CLAUDE.md, règle 12).
Ces cas serviront aussi de jeu d'essai pour l'écran d'anomalies de l'import (SPEC F2).

## Codes en double ou mal formés
| Page | Filière, semestre | Problème |
|---|---|---|
| 11, 15 | Chimie industrielle et Bioprocédés, S7 | EPD-GP-4011 et EPD-GP-4012 désignent à la fois Économie industrielle / Analyse financière et deux EC de l'UE EPD-GP-401 |
| 12 | Chimie industrielle, S8 | EPD-GP-4321 utilisé pour deux EC ; UE EPD-GP-432 utilisée pour deux UE ; UE « EPD-TCO401 » sans tiret |
| 13 | Chimie industrielle, S9 | EPD-GP-5213 utilisé pour deux EC |
| 17 | Bioprocédés, S9 | UE EPD-GP-521 utilisée pour deux UE ; EC EPD-GP-5111/5112 rattachés à l'UE 521 |
| 41, 45 | BCI et TPO, S9 | EPD-GC-5011 utilisé pour quatre EC ; « EPD-GG-5111 » (GG au lieu de GC) |
| 60 | Génie logiciel, S5 | UE « EPD-GIT 309 » (espace) |
| 62 | Génie logiciel, S7 | UE EPD-GIT-412 utilisée pour deux UE ; EPD-GIT-4121 pour deux EC ; « EPD-TC0 » (zéro au lieu de O) |
| 70 | Réseaux et télécoms, S9 | EPD-GIT-5111 utilisé pour deux EC ; EC « EPD-GIT-515 » (code d'UE) |
| 74, 77 | QHSE, S6 et S9 | préfixe « FGI- » ; « EPD-QSE--332 » ; UE EPD-QSE-521 en double ; UE EPD-QSE-511 sans intitulé |
| 137 | Mécatronique, S6 | EPD-GM3021 utilisé pour deux EC |
| 155, 164, 185 | Sciences de l'ingénieur, L1 S1 | EPD-TCO-1131 utilisé pour deux EC |
| 158 | Sciences de l'ingénieur, L2 S4 | EPD-TCO2252 utilisé pour deux EC |
| 170 | EEA, M1 S7 | aucun code d'EC ni d'UE (« EPD-EEA » seul) ; intitulés d'UE qui ne correspondent pas aux EC |

## Valeurs manquantes ou incohérentes
- p. 60 : EPD-GIT-3012 (GL, S5), TH absent.
- p. 62 : EPD-GIT-4031 (GL, S7), crédits absents.
- p. 62 : EPD-GIT-4121 (GL, S7, Ingénierie et conception logicielle), TH 45 pour CM+TD+TP+TPE = 40 ; EPD-GIT-4042 (Bases de données avancées), TH 45 pour 50. Relevé le 14/12/2026 en recopiant la grille GL.
- p. 63 : GL S8, la ligne « TOTAL PAR PARCOURS » (CM 248, TD 60, TP 98) ne correspond pas à ses EC (239, 62, 105).
- p. 66 : RT S5, UE EPD-GIT-311 à 6 crédits pour 5 dans ses EC ; total des EC 31 crédits pour 30 annoncés. **Tranché par Boris le 14/12/2026 : 30 crédits au plus par semestre, le surplus est retiré** (fichier de démonstration : EPD-GIT- 3122 passe de 3 à 2 crédits, UE EPD-GIT-311 et 312 de 6 à 5) ; codes d'EC avec une espace (« EPD-GIT- 3111 », « EPD-GIT- 3121 »…, aussi p. 68 pour EPD-GIT- 418).
- p. 67 : RT S6, UE « EPD-GIT 312 » (sans tiret), alors qu'EPD-GIT-312 désigne déjà une autre UE au S5 ; la ligne de totaux donne TPE 25 pour 63 dans ses EC.
- GL et RT : 23 codes d'EC communs, 17 identiques (mutualisés), 6 différents d'une filière à l'autre : EPD-GIT-3081 (Programmation logique / Projet tutoré), EPD-GIT-3091 (Programmation JEE / Électronique des composants), EPD-HSE-5011 et 5012 (intitulés décalés), EPD-TCO-3111 (« Techniques communication » / « Techniques de communication »), EPD-TCO-3112 (« Éducation physique et sportive » / « Sport »).
- p. 123 à 133 : IPME et Génie climatique, totaux CM/TD/TP vides ; S6 IPME sans total.
- p. 128 : Mémoire et Stage (IPME, S10), la colonne TI contient 15 et 12 (crédits recopiés).
- p. 132, 133 : Génie climatique S8 et S9 incomplets (UE à 8 et 16 crédits avec un seul EC listé).
- p. 39 : BCI S7, total 405 h ; p. 43 : TPO S7, total 465 h pour une grille identique.
- p. 191 : Master 1 Énergie S8, total des crédits à 240.
- p. 161 : Master 1 Mécanique et matériaux S8, 36 crédits avec une UE « optionnelle » de 6 EC à 2 crédits.
- p. 162, 163 : semestre 9 libellé « Master 1 » au lieu de Master 2.
- p. 103 : Technologies biomédicales, pas de semestre 9.
- p. 71 : la grille S10 de Réseaux et télécoms porte l'en-tête « Sécurité des systèmes d'information ».

## Référentiel
- Tableau 1 (p. 5) : QHSEI annonce 4 filières (QN, HI, SI, EI), une seule grille existe (QHSE industriels).
- Tableau 1 : la filière Chimie appliquée (CA) des Sciences de l'ingénieur n'a pas de grille.
- Tableau 1 : GPTB nomme la filière « Capteurs, instrumentation et mesures », la grille « Métrologie et instrumentation ».
- Intitulés abîmés par la conversion du document : « STATPEQUE », « PARTPEELLES », « INVESTPEGATION », « COMPUTPENG », « ARTPEFICIELLE », « POLITPEQUE », « TPEC ». Les intitulés corrects sont évidents mais à confirmer.
- Crédits décimaux (2,5) et TH décimaux (37,5) dans les Sciences de l'ingénieur : le modèle de données doit les accepter.
