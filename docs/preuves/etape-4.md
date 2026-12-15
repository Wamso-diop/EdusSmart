# Preuve (version légère) — Étape 4 : emploi du temps et séances

Date : 15 décembre 2026. Version légère demandée par Boris : tests, captures et limites, sans revue de sécurité complète ni sous-agent de relecture.

**Statut : livré, sauf les notifications.** Les deux critères du plan sont remplis :
- un conflit d'enseignant est refusé avec un message clair, par exemple « Clarisse Ngo Nlend a déjà une séance du 15/12 à 08 h 00 au 15/12 à 10 h 00 » ;
- l'accueil de l'étudiant affiche la bonne séance (la prochaine non annulée de sa classe) avec un compte à rebours.

Les notifications de report et d'annulation sont reportées à l'étape 8 (voir les limites).

## Décisions de Boris appliquées (14/12/2026)

- **Classe** = filière + niveau + année académique, sans groupes de TD ou de TP. L'année en cours est 2026-2027 (paramètre `ANNEE_ACADEMIQUE`).
- **Heures libres** : il n'y a pas de créneaux fixes.
- **Rattachement** : l'administrateur rattache chaque chef de département à son département.

## Ce qui est livré

**Modèle** (migration `0007`) : `Classe`, `ChefDepartement`, `Enseignement`, `Seance`, `SeanceClasse`. Les dates sont en UTC dans la base et affichées en heure de Douala.

**Planification** (`services/seances.py`, routes `/seances`, réservées au chef de département et à l'administrateur) :
- **Création** : les contrôles portent sur l'horaire, l'EC et l'enseignant.
  - L'horaire doit préciser son fuseau, se terminer après son début, durer 8 h au plus et ne pas être dans le passé.
  - L'EC doit figurer au programme de chaque classe, et le type (CM, TD ou TP) doit avoir des heures dans la grille.
  - L'enseignant doit avoir le rôle enseignant, et la filière doit relever du département du chef.
- **Conflits refusés (409)**, dans cet ordre : enseignant, classe, salle. Deux séances qui se touchent (10 h-12 h, puis 12 h-14 h) ne sont pas en conflit.
- **Report et annulation** :
  - motif obligatoire de 3 caractères au moins ;
  - seule une séance encore planifiée est modifiable ;
  - un report vérifie de nouveau les conflits ;
  - chaque action est inscrite au journal d'audit.
- **Lecture** (`GET /seances?du=&au=`, 6 semaines au plus), selon le périmètre :
  - étudiant : sa classe ;
  - enseignant : ses séances ;
  - responsable : ses filières ;
  - chef : son département ;
  - scolarité et administrateur : toute l'école.
- **Liste des enseignants** pour le formulaire : nom et prénom seulement, ni e-mail ni matricule.
- **Heures par EC et par type** (`GET /seances/heures`) : heures prévues par la grille, faites et planifiées. Réservé aux rôles de gestion, dans leur périmètre.

**Écrans :**
- **Comptes** (administrateur) : la carte « Chefs de département » rattache un chef à un ou plusieurs départements, comme la carte des responsables de filière.
- **Emploi du temps** (tous les rôles) :
  - semaine du lundi au samedi (le dimanche seulement s'il a une séance), navigation d'une semaine à l'autre, semaine gardée dans l'URL ;
  - bloc fort : la prochaine séance, le nombre de séances et d'heures de la semaine ;
  - séance annulée barrée avec son motif, séance reportée avec son motif.
- **Planifier une séance** (chef, administrateur) :
  - choix de la classe, de l'EC (programme publié du niveau), du type (seulement ceux qui ont des heures), de l'enseignant, de l'horaire et du mode ;
  - un conflit s'affiche en clair ; après la création, on arrive sur la semaine de la séance.
- **Reporter et annuler** : depuis l'emploi du temps, dans une boîte de dialogue native qui se ferme avec Échap.
- **Accueil étudiant** branché sur les vraies séances :
  - prochain cours avec un compte à rebours mis à jour toutes les 30 s ;
  - la journée (avec une frise sur grand écran) et les jours qui viennent.
- **Programme** (gestion) : pour chaque EC, une barre par type montre les heures faites et planifiées, comparées à la grille.

## Vérifications lancées

| Commande | Résultat |
|---|---|
| `uv run pytest --cov=app` | **257 tests réussis**, couverture globale 99 % |
| `services/seances.py` | 99 % |
| `routers/seances.py`, `routers/responsables.py` | 100 % |
| `uv run ruff check .` | aucune erreur |
| `npx tsc -b`, `npx eslint .` | aucune erreur |
| `npx vitest run` | 12 tests réussis, dont les semaines, l'heure de Douala et le compte à rebours |

**Tests marquants :**
- **Conflits** : enseignant, classe et salle (sans tenir compte des majuscules) ; les séances qui se touchent sont acceptées ; le report vérifie les conflits en ignorant la séance elle-même.
- **Accès** :
  - planification refusée à l'étudiant, à l'enseignant, au responsable et à la scolarité ;
  - un chef sans département est refusé (403) ;
  - un chef ne voit pas les séances d'un autre département ;
  - le rattachement des chefs est réservé à l'administrateur.
- **Lecture par rôle** : chacun ne voit que son périmètre, et la période demandée est bornée.
- **Heures** (horloge simulée) : 2 h faites et 3 h planifiées en CM ; une séance annulée ne compte pas.

**Parcours vérifiés dans le navigateur** (scripts Playwright ponctuels, sans erreur JavaScript) :
- **Chef** : rattachement à GIT, planification avec conflit puis réussite, report, annulation (motif vide refusé, fermeture par Échap).
- **Étudiant** : accueil et emploi du temps à 360, 1280 et 1600 px, en clair et en sombre.

## Captures

Dans `captures/etape-4/` :
- `accueil-etudiant-360.png`, `accueil-etudiant-1280.png` ;
- `emploi-du-temps-etudiant-360.png`, `emploi-du-temps-etudiant-1280.png`, `emploi-du-temps-chef-1280-sombre.png` ;
- `planifier-conflit-360.png`, `planifier-conflit-1280.png` ;
- `reporter-1280-sombre.png` ;
- `heures-programme-360.png`, `heures-programme-1280.png`.

## Limites connues

- **Notifications de report et d'annulation** : pas encore faites. Elles seront construites avec le système de notifications de l'étape 8. D'ici là, la classe voit le motif dans son emploi du temps et sur son accueil.
- **Une seule classe par séance dans le formulaire** : l'API en accepte jusqu'à 10, mais un cours mutualisé GL et RT doit se planifier deux fois à l'écran.
- **Filières hors périmètre** : le formulaire les propose. Le serveur refuse avec un message clair, mais la liste n'est pas encore filtrée.
- **Statut des séances** : il ne passe pas encore à « en cours » ni à « terminée », ce que fera l'étape 5 avec la salle virtuelle. En attendant, une séance non annulée dont l'heure de fin est passée compte comme faite.
- **Table `Enseignement`** (affectation d'un enseignant à un EC et une classe) : créée mais pas encore utilisée. Le chef choisit librement l'enseignant de chaque séance.
- **Accueil étudiant** : les cartes CC, Présence et Dernière note sont retirées en attendant les vraies données (étapes 5 à 7). L'accueil enseignant reste la maquette de l'étape 1.
- **Pas de revue de sécurité complète ni de relecture par un sous-agent** (version légère). Les tests de bout en bout dans `e2e/` ne couvrent pas encore ces écrans.
