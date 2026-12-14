# Preuve (version légère) — Étape 3 : référentiel et import de la grille

Date : 14 décembre 2026. Version légère demandée par Boris : tests, captures et limites, sans revue de sécurité complète ni sous-agent de relecture.

**Statut : livré.** Les trois critères du plan sont remplis :
- l'import du fichier de démonstration GIT crée les bons objets ;
- un EC partagé par deux filières n'existe qu'une fois ;
- les anomalies sont listées.

## Ce qui est livré

**Modèle** (migration `0006`, testée en montée et en descente) :
- `UE` : filière, semestre de 1 à 10, code unique par filière, crédits décimaux, centre d'intérêt ;
- `EC` : code unique, CM, TD, TP, TPE, TH, crédits ;
- `UE_EC` : la mutualisation.

**Import de la grille** (`services/import_grille.py`, routes `/grille/lire`, `/grille/verifier`, `/grille/publier`, scolarité et administrateur) :
- **Lecture sûre** : 2 Mo, bombe zip, lignes et colonnes bornées. Le fichier n'est jamais stocké, et le module est partagé avec l'import des comptes.
- **Anomalies signalées sans rien corriger :**
  - codes : mal formés (espace, minuscule, double tiret), zéro à la place du O, code d'EC identique à un code d'UE ;
  - heures et crédits : TH différent de CM+TD+TP+TPE, crédits d'UE différents de la somme de ses EC, **plus de 30 crédits par semestre** (décision de Boris) ;
  - doublons d'UE ou d'EC ;
  - filière inconnue ou ambiguë, semestre hors des niveaux de la filière ;
  - valeurs absentes, négatives, trop longues, ou formule Excel ;
  - UE déjà publiée, EC déjà connu sous un autre intitulé.
- **Publication** : tout ou rien, après une nouvelle analyse côté serveur. Les anomalies envoyées par le client sont ignorées, une publication concurrente renvoie 409, et chaque publication est inscrite au journal d'audit.
- **Mutualisation** : un même code d'EC, avec le même intitulé et les mêmes volumes, ne crée qu'un seul EC relié à plusieurs UE.

**Écrans :**
- **Grille** (scolarité, administrateur) : dépôt du fichier, cartes des lignes en anomalie avec correction sur place, « Vérifier à nouveau », « Publier la grille ». Un fichier de grille déposé par erreur dans l'import des comptes renvoie vers cet onglet.
- **Programme** (rôles de gestion) : filière, niveau, semestres, UE et EC, avec le filtre gardé dans l'URL.
- **Mes cours** (étudiant, délégué) :
  - bloc fort : sa filière, son niveau, et l'année en chiffres (crédits, EC, heures encadrées, travail personnel) ;
  - sélecteur de semestre, UE et EC, mention « commun à N filières ».

**Données de démonstration** (`backend/scripts/grille_demo_git.py`) :
- `grille-demo-git-brute.xlsx` : recopie fidèle du PDF, GL et RT (120 lignes). Les totaux de chaque semestre ont été recalculés et comparés à ceux du PDF.
- `grille-demo-git.xlsx` : version conforme (112 lignes), publiée par Boris le 14/12/2026. Les corrections sont listées dans `docs/referentiel/anomalies-grille.md`.

## Vérifications lancées

| Commande | Résultat |
|---|---|
| `uv run pytest --cov=app` | **212 tests réussis**, couverture globale 99 % |
| `routers/grille.py` | 100 % |
| `services/import_grille.py` | 99 % |
| `services/classeur.py` | 93 % |
| `uv run ruff check .` | aucune erreur |
| `npx tsc -b`, `npx eslint .` | aucune erreur |
| `npx vitest run` | 7 tests réussis |

**Tests marquants :**
- la grille brute signale toutes les anomalies réelles relevées dans le PDF ;
- la grille conforme passe sans anomalie et se publie, avec moins d'EC que de liens (mutualisation) ;
- la règle des 30 crédits : 33 refusés, 30 acceptés ;
- accès :
  - import réservé à la scolarité et à l'administrateur, 5 autres rôles refusés ;
  - programme refusé sans connexion (401) et pour un compte en attente (403) ;
  - filière inconnue (404).

**Parcours vérifiés dans le navigateur** (scripts Playwright ponctuels, 360 et 1280 px, sans erreur JavaScript) :
- **Grille** : dépôt, anomalies, correction sur place, « prête à être publiée » ;
- **Programme** : en responsable de filière, GL niveaux 3 et 4 ;
- **Mes cours** : en étudiant de démonstration, en clair et en sombre.

## Captures

Dans `captures/etape-3/` :
- `grille-anomalies-360.png`, `grille-anomalies-1280.png`, `grille-prete-360.png` ;
- `programme-gestion-360.png` ;
- `mes-cours-360.png`, `mes-cours-1280.png`, `mes-cours-1280-sombre.png`.

## Limites connues

- **Matières retirées pour rendre la grille GIT conforme** : 4 semestres passent sous 30 crédits (GL S7 : 24 ; RT S5 : 27, S6 : 21, S9 : 25). Les matières retirées doivent être recodées par la scolarité.
- **Intitulés abîmés par le PDF** (« STATPEQUE », « PARTPEELLES »…) : affichés tels quels, à corriger par la scolarité.
- **Grille publiée non modifiable** : aucune modification ni suppression à l'écran. Une seconde publication de la même UE est signalée comme anomalie.
- **Sur téléphone**, chaque ligne à corriger dans l'écran Grille est longue, car tous les champs y sont visibles.
- **Pas encore de tables Classe ni Semestre** (SPEC). Le semestre est un numéro sur l'UE, et les classes viendront avec l'emploi du temps (étape 4).
- **Pas de revue de sécurité complète ni de relecture par un sous-agent** (version légère). Les tests Playwright de bout en bout dans `e2e/` ne couvrent pas encore ces écrans.
