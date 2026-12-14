# Preuve (version légère) — Étape 3 bis : inscription des étudiants et validation

Date : 14 décembre 2026. Version légère demandée par Boris : tests, captures et limites, sans revue de sécurité complète ni sous-agent de relecture.

**Statut : livré.** Cette étape a été faite avant l'étape 3, à la demande de Boris. Seuls les départements et les filières du référentiel existent ; les UE, les EC et l'import de la grille relèvent de l'étape 3.

## Ce qui est livré

**Décisions de Boris du 14/12/2026 appliquées :**
- inscription libre de l'étudiant (matricule, nom, prénom, e-mail, filière, niveau, mot de passe d'au moins 10 caractères) ;
- compte **en attente** jusqu'à la décision du responsable de sa filière ;
- niveaux 1 et 2 = **Tronc commun**, géré par un seul responsable ; les filières couvrent les niveaux 3 à 5 ;
- le département GIT ne compte que RT et GL (SSI et MSI retirées, migration `0005`).

**Fonctionnalités :**
- **Formulaire en quatre étapes** avec indicateur numéroté. Aucun défilement à 360 × 760 ni à 1280 × 800, même avec les messages d'erreur affichés. Une étape déjà faite se rouvre d'un clic, et la saisie est conservée.
- **Compte en attente ou refusé** : seul un écran d'attente est accessible, avec le motif en cas de refus. Toute route métier répond 403.
- **Responsable de filière** : il voit les demandes de **ses** filières seulement, et il valide ou refuse avec un motif d'au moins 3 caractères.
- **Administrateur** :
  - il rattache ou détache un responsable à une ou plusieurs filières (`/responsables`) ;
  - il voit et traite toutes les demandes.
- **Journal d'audit** de chaque inscription, de chaque décision et de chaque rattachement.

## Vérifications lancées

| Commande | Résultat |
|---|---|
| `uv run pytest --cov=app` | **165 tests réussis**, couverture globale 99 % |
| Couverture `services/inscriptions.py`, `routers/inscriptions.py`, `routers/responsables.py` | **100 %** |
| `uv run ruff check .` | aucune erreur |
| `npx tsc -b`, `npx eslint .` | aucune erreur |
| `npx vitest run` | 7 tests réussis |

**Règles d'accès testées, refus compris :**
- un responsable ne voit que sa filière ;
- celui d'une autre filière est refusé (404) ;
- une demande déjà traitée renvoie 409 ;
- un compte du personnel n'est pas une demande ;
- les rôles non autorisés reçoivent 403, et une requête sans connexion 401 ;
- le rattachement est réservé à l'administrateur (5 rôles refusés) ;
- on ne peut rattacher qu'un compte ayant le rôle `resp_filiere` ;
- le responsable rattaché au tronc commun voit bien les demandes de niveau 1.

**Parcours vérifiés dans le navigateur** (Playwright, scripts ponctuels) :
- inscription, puis compte en attente, puis validation par le responsable, puis accès à l'accueil ;
- défilement mesuré à chaque étape du formulaire ;
- rattachement puis détachement d'un responsable au tronc commun par l'administrateur, sans erreur JavaScript.

## Captures

Dans `captures/etape-3bis/` :
- `inscription-etape1-1280.png`
- `inscription-etape3-360.png`
- `inscription-etape4-1280.png`
- `responsables-360.png`
- `responsables-1280.png`

## Limites connues

- Un étudiant **refusé ne peut pas refaire sa demande**. Il faut pour l'instant passer par l'administrateur.
- Les tests Playwright de bout en bout de l'étape 2 (`e2e/`) ne couvrent pas encore l'inscription ni les nouveaux écrans. Les parcours ont été vérifiés par des scripts ponctuels.
- Un compte sans rôle arrive sur l'accueil étudiant.
- Pas de revue de sécurité complète ni de relecture par un sous-agent (version légère).
