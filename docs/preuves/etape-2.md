# Preuve — Étape 2 : authentification et rôles

Date : 14 décembre 2026. Rapport rédigé pour le porteur du projet (Boris) et pour les relecteurs des étapes suivantes.

**Statut : livré, une décision attendue de Boris** (§ 6, gestion des comptes du personnel). La règle la plus sûre est appliquée en attendant.

## Périmètre livré (SPEC F1, PLAN étape 2)

**Décisions de Boris du 14/12/2026 appliquées :**
- premier accès par **mot de passe provisoire** généré à l'import et remis par la scolarité, sans envoi d'e-mail ;
- mot de passe de **10 caractères minimum**, sans règle de composition, qui refuse les mots de passe courants, le matricule et l'e-mail ;
- **import Excel** avec les colonnes matricule, nom, prénom, e-mail (facultatif) et rôles.

**Backend :**
- **Modèles** `Utilisateur`, `Role` (7 rôles de la SPEC), `UtilisateurRole`, `JetonRafraichissement`, `AuditLog`.
- **Migration** `0002_comptes`, rejouée par chaque test. Un test vérifie qu'elle crée exactement le schéma des modèles.
- **Connexion** par matricule (insensible à la casse) ou par e-mail :
  - JWT d'accès HS256 de 15 min, algorithme imposé ;
  - les rôles sont **relus en base** à chaque requête ;
  - les jetons d'accès sont invalidés dès un changement ou une réinitialisation du mot de passe.
- **Session de 30 jours** par cookie `httpOnly; Secure; SameSite=Strict`, limité au chemin `/api/auth` :
  - **rotation** à chaque rafraîchissement, mise à jour atomique ;
  - **délai de grâce de 60 s** pour deux onglets ou une réponse perdue sur réseau lent ;
  - **réutilisation détectée** (vol de cookie) : toute la session est révoquée et l'événement est journalisé ;
  - chaque révocation a un motif : rotation, déconnexion, mot de passe ou réutilisation.
- **Changement de mot de passe obligatoire** au premier login : tant que le mot de passe est provisoire, toutes les autres routes répondent 403 `changement_mot_de_passe_requis`.
- **Dépendances de contrôle d'accès** `utilisateur_authentifie`, `utilisateur_courant` et `exige_role(...)`. Le périmètre par département, filière ou EC sera ajouté à l'étape 3 avec ces objets.
- **Limitation et verrouillage :**
  - 5 échecs depuis un même appareil (IP et identifiant) le bloquent 15 min ;
  - le compte lui-même est bloqué après 20 échecs, d'où qu'ils viennent ;
  - au-delà de 100 échecs par IP en 5 min, réponse 429 ;
  - **seuls les échecs comptent**, si bien qu'une salle entière derrière la même adresse n'est pas bloquée ;
  - la réponse est **identique** pour un compte inconnu, un mauvais mot de passe et un compte bloqué : on ne peut pas savoir si un matricule existe.
- **Import des comptes** `/comptes/import` :
  - mode aperçu, puis création **tout ou rien** ;
  - vérifications : 2 Mo au plus, taille décompressée bornée (bombe zip), 500 comptes par fichier, colonnes bornées, cellules qui commencent comme une formule refusées, cellules de la fiche forcées en texte ;
  - la fiche `.xlsx` des mots de passe provisoires est remise une seule fois et n'est pas conservée ;
  - en cas d'import concurrent, réponse 409 ;
  - la route s'exécute dans un pool de threads et ne bloque pas le serveur.
- **Réinitialisation** `/comptes/reinitialiser` (mot de passe oublié) : nouveau mot de passe provisoire, sessions fermées, blocages levés.
- **Droits sur les comptes** : la scolarité gère les étudiants et les délégués ; l'administrateur gère tous les comptes (§ 6).
- **Journal d'audit**, sans aucun secret (clés sensibles retirées, vérifié par un test) : création de compte, changement et réinitialisation de mot de passe, verrouillage, réutilisation de jeton.
- **Seed** `scripts/seed.py` : un compte de démonstration par rôle. Il refuse de tourner en production.
- **Configuration sûre par défaut** : sans `ENV`, le backend se comporte en production (`JWT_SECRET` exigé, pas de `/docs`, pas de seed).
- **Déploiement :**
  - `frontend/nginx.conf` lit l'IP réelle transmise par le proxy TLS (`set_real_ip_from`) ;
  - route d'import limitée à 2 Mo, avec 120 s de délai ;
  - une seule couche de confiance dans l'en-tête `X-Forwarded-For` (uvicorn `--forwarded-allow-ips=127.0.0.1`).

**Frontend :**
- **Routes réelles** (React Router) :
  - `/connexion`, construite depuis la maquette validée, sans drapeau ;
  - `/premier-mot-de-passe` ;
  - `/`, avec un accueil selon le rôle :

    | Rôle | Accueil |
    |---|---|
    | étudiant, délégué | accueil étudiant |
    | enseignant | accueil enseignant |
    | scolarité, admin | page « Comptes » |
    | responsable de filière, chef de département | accueil d'attente |

  - `/statut`, la page technique de l'étape 0.
- **Jeton d'accès en mémoire seulement**, jamais dans localStorage. La session revient au rechargement grâce au cookie.
- **Client API** : il ajoute l'en-tête `Authorization`. Sur une 401, il rafraîchit la session une seule fois (une seule requête pour plusieurs 401 simultanées) et rejoue la requête. Seule une 401 ferme la session : une erreur serveur passagère ne déconnecte personne.
- **Page « Comptes »** : import avec rapport d'anomalies ligne par ligne, téléchargement de la fiche, réinitialisation.
- **Coquille** : vrai nom et rôle de l'utilisateur, bouton « Se déconnecter » sur téléphone et sur ordinateur.
- Les accueils étudiant et enseignant restent les maquettes validées, avec le vrai prénom. Leurs données sont branchées aux étapes 3 à 7 (commentaire `shortcut:` dans `App.tsx`).
- La feuille de composants est sortie de `prototypes/` vers `src/styles/composants.css`. La maquette de connexion a été retirée, remplacée par la vraie page.

## 1. Commandes lancées et résultats

| Commande | Résultat |
|---|---|
| `uv run pytest --cov=app` | **125 passés**, couverture totale 99 % |
| `uv run ruff check .` / `ruff format --check` | aucune erreur |
| `uv run pip-audit` | aucune vulnérabilité connue |
| Migrations : `upgrade head` → `downgrade base` → `upgrade head` | OK (et vérification schéma = modèles) |
| `npx tsc -b --noEmit` / `npx eslint .` | aucune erreur |
| `npx vitest run` | 7 passés : règle du mot de passe, rafraîchissement et rejeu du client API |
| `npm run build` + `npm run size` | bundle initial **86,7 Ko gzip** (budget 250 Ko), chaque écran chargé à la demande |
| `npm audit --audit-level=high` | 0 vulnérabilité haute ou critique (4 modérées, outils de développement) |
| `npm run gen:api` | client TypeScript régénéré depuis l'OpenAPI |

### Couverture des services et du contrôle d'accès

| Fichier | Couverture |
|---|---|
| `core/security.py` (JWT, argon2) | 100 % |
| `core/deps.py` (accès) | 100 % |
| `routers/auth.py`, `routers/comptes.py` | 100 % |
| `services/mots_de_passe.py`, `services/limiteur.py`, `services/audit.py` | 100 % |
| `services/auth.py` | 98 % |
| `services/import_comptes.py` | 95 % |

## 2. Une règle d'accès, un test (refus compris)

| Règle | Test |
|---|---|
| Pas de jeton, jeton falsifié, autre clé, `alg: none`, mauvais type, jeton expiré : refus | `test_jetons.py`, `test_moi_exige_un_jeton` |
| Compte désactivé, même déjà connecté : refus | `test_compte_desactive_refuse`, `test_compte_desactive_apres_connexion_perd_l_acces` |
| Mot de passe provisoire : toutes les routes refusées sauf changement, profil, déconnexion | `test_mot_de_passe_provisoire_bloque_les_autres_routes` |
| Après un changement ou une réinitialisation, les anciens jetons sont refusés | `test_changement_de_mot_de_passe`, `test_reinitialisation_ferme_les_sessions` |
| Import refusé sans connexion et aux 5 autres rôles | `test_import_sans_connexion_refuse`, `test_import_refuse_aux_autres_roles` |
| Création et réinitialisation des comptes du personnel réservées à l'admin (5 rôles) | `test_comptes_du_personnel_reserves_a_l_admin`, `test_scolarite_ne_reinitialise_pas_le_personnel` |
| Rôle insuffisant pour réinitialiser : refus | `test_reinitialisation_compte_inconnu_ou_role_insuffisant` |
| Route protégée : mauvais rôle refusé, de bout en bout | `e2e/auth.spec.ts` « une route protégée refuse un mauvais rôle » |

## 3. Tests Playwright (`npx playwright test`)

**109 passés, 3 ignorés.** Les 3 ignorés sont le parcours qui crée des comptes : volontairement exécuté une seule fois, sur ordinateur, pour ne pas créer deux fois les mêmes comptes. La pile complète tourne : FastAPI, base neuve, seed, build de production.

**Parcours couverts :**
- **Les 7 rôles** se connectent, arrivent sur l'accueil de leur rôle, gardent leur session au rechargement (aucun jeton dans localStorage ni dans `document.cookie`), puis se déconnectent ; la page d'accueil les renvoie ensuite à la connexion. C'est le critère du PLAN.
- Champs vides, mauvais mot de passe, réseau coupé, « Mot de passe oublié ? ».
- **Parcours complet d'un nouvel étudiant** :
  1. la scolarité importe deux comptes, puis reçoit la fiche ;
  2. elle réinitialise un compte ;
  3. l'étudiant se connecte avec le mot de passe provisoire ;
  4. le changement lui est imposé, même s'il tente d'aller sur l'accueil ;
  5. « azertyuiop » est refusé comme trop courant ;
  6. un mot de passe valide le mène à son accueil.
- Cinq échecs bloquent l'appareil ; la réponse reste identique.
- **Import d'un fichier volontairement fautif** (`e2e/fichiers/comptes-anomalies.xlsx`) : les 5 anomalies sont listées et rien n'est créé.
- **Contrôles sur chaque écran** : audit axe WCAG 2.0/2.1 A et AA sans violation, aucune erreur console ni violation de CSP, aucun défilement horizontal. Les maquettes de l'étape 1 et le test de fumée de l'étape 0 passent toujours.

**Captures** dans `docs/preuves/captures/etape-2/`, à 360 et 1280 px, en clair et en sombre :
- connexion, avec et sans erreur ;
- premier mot de passe ;
- comptes avec anomalies ;
- comptes créés ;
- réinitialisation ;
- accueil d'un chef de département.

Les captures « comptes créés » et « réinitialisation » n'existent qu'à 1280 px : elles viennent du parcours qui ne tourne qu'une fois.

**Vérification visuelle** : elle a trouvé trois défauts que axe ne voyait pas, tous corrigés :
- boutons secondaires blancs sur blanc : axe classe ce contraste « incomplet » avec un fond transparent ; nouvelle variante `m-btn--trait` ;
- débordement à 360 px dû au nom du fichier choisi ;
- barre du haut étirée quand la barre d'onglets est absente.

## 4. Revue de sécurité

- **`/security-review` indisponible** : la commande compare la branche à `origin/HEAD`, or le dépôt n'a pas de remote (décision de Boris : aucun push). Elle est remplacée par le sous-agent `security-auditor`.
- **Audit du sous-agent `security-auditor`** (il n'a pas écrit le code) : 0 critique, 2 hautes, 4 moyennes, 6 basses.

  | Constat | Correction |
  |---|---|
  | **H1** En production, tous les clients avaient l'adresse du proxy TLS : 20 tentatives d'une seule personne bloquaient toute l'école, sessions comprises. | IP réelle lue par nginx ; seuls les échecs comptent ; plus de limite sur `/rafraichir` ; seuils relevés. Test : 15 connexions réussies depuis une même IP ne sont pas bloquées. |
  | **H2** Un import gelait le seul worker pendant plusieurs minutes ; un 504 de nginx faisait perdre la fiche. | Route synchrone (pool de threads), 500 comptes au plus, colonnes bornées, délai nginx de 120 s pour cette route. |
  | **M1** Le verrouillage révélait quels matricules existent. | Réponse unique ; même calcul argon2 dans tous les cas. Test `test_compte_inconnu_et_compte_bloque_indiscernables`. |
  | **M2** N'importe qui pouvait bloquer une promotion entière. | Blocage par appareil (5), puis par compte (20). Test `test_un_tiers_ne_bloque_pas_l_etudiant`. |
  | **M3** La scolarité pouvait prendre le contrôle d'un compte du personnel. | Règle sûre appliquée, **à confirmer par Boris** (§ 6). |
  | **M4** Deux rafraîchissements simultanés : fausse alerte de vol, ou vol non détecté. | Mise à jour atomique et délai de grâce. Tests dédiés. |
  | **B1** Formule possible dans la colonne e-mail. | Colonne contrôlée, cellules de la fiche forcées en texte. |
  | **B2** Pas de `no-store` sur les réponses contenant des mots de passe. | Ajouté. |
  | **B3** Configuration non sûre par défaut. | `ENV=prod` par défaut. |
  | **B4** Course sur le compteur d'échecs. | Incrément atomique (`UPDATE … RETURNING`). |
  | **B5** Matricule sensible à la casse. | Normalisé en majuscules. |

  Non corrigés, notés en limites (§ 6) :
  - **B6** : pas d'expiration du mot de passe provisoire, pas de durée maximale de session ;
  - **I3** : périmètre des rôles à l'étape 3 ;
  - **I4** : journal des connexions réussies.

## 5. Relecture par un sous-agent (`code-reviewer`, n'a pas écrit le code)

**Avis rendu :**
- Le code est propre et bien testé, cohérent avec le plan approuvé, et les critères du PLAN sont couverts.
- Verdict « pas prêt à clore » à cause des points ci-dessous, **tous corrigés** depuis.

| Constat | Correction |
|---|---|
| **B1** Limite par IP partagée avec `/rafraichir`, qui bloquerait un campus. | Corrigé (voir H1). |
| **I1** La rotation coupait des sessions légitimes (deux onglets, réseau lent). | Délai de grâce de 60 s. |
| **I2** Fausses alertes de vol après un changement de mot de passe. | Motifs de révocation. Test : aucune alerte. |
| **I3** Le cookie n'était pas effacé quand le rafraîchissement échouait. | Réponse construite à la main. Test sur l'en-tête `Set-Cookie`. |
| **I4** Le nettoyage mémoire du limiteur ne faisait rien. | Corrigé, test ajouté, couverture 100 %. |
| **I5** Le client ne rejouait pas `/auth/moi` ni `/auth/mot-de-passe`. | Corrigé. |

Corrections mineures :
- DESIGN.md mis à jour (connexion sans activation, page « Comptes », bouton `m-btn--trait`) ;
- import concurrent : 409 ;
- téléchargement de la fiche fiabilisé ;
- coquille de gestion sans onglet unique ni bouton inactif ;
- liens `aria-describedby` des messages d'erreur ;
- libellé du bouton « œil » qui alterne entre « Afficher » et « Masquer » ;
- liste des rôles adaptée à l'admin.

**Écarts avec le plan approuvé :**
- la réinitialisation se fait par identifiant (`POST /comptes/reinitialiser`) et non par `/comptes/{id}/…`, faute de liste des comptes à cette étape ;
- les anomalies sont présentées en liste plutôt qu'en tableau, plus lisible à 360 px ;
- la liste de mots de passe courants contient environ 80 entrées de 10 caractères et plus, complétées par la détection des suites et des répétitions, et non environ 1 000 entrées : les mots de passe plus courts sont déjà refusés par la longueur.

## 6. Ce qui reste à faire et limites connues

**Décision attendue de Boris (M3) :**
- Règle appliquée : **la scolarité crée et réinitialise les comptes des étudiants et des délégués** ; seul l'administrateur gère les comptes du personnel (enseignants, responsables de filière, chefs de département, scolarité, administrateurs). Sinon, un agent de scolarité pourrait réinitialiser le compte d'un enseignant et prendre ses droits sur les notes.
- Si l'école veut que la scolarité crée aussi les comptes des enseignants, il suffit d'ajouter le rôle à `ROLES_SCOLARITE` dans `services/import_comptes.py`.

**Limites :**
- **Proxy TLS de l'école** : la correction de H1 suppose qu'il est sur la même machine et qu'il transmet `X-Forwarded-For`. S'il est ailleurs, remplacer `127.0.0.1` par son adresse dans `nginx.conf`. C'est à vérifier au déploiement.
- **Compteurs en mémoire** : ceux des échecs par IP et par appareil sont valables avec un seul worker uvicorn (choix de déploiement) et sont remis à zéro au redémarrage. Le verrou par compte, lui, est en base.
- **B6** (audit) : le mot de passe provisoire n'expire pas, et une session renouvelée régulièrement n'a pas de durée maximale absolue. À décider : par exemple 14 jours pour le provisoire, 90 jours au total pour une session.
- **I4** (audit) : les connexions réussies ne sont pas journalisées, donc on ne peut pas savoir qui a utilisé un mot de passe provisoire en premier.
- **I3** (audit), pour l'étape 3 : les rôles `resp_filiere` et `chef_departement` n'ont pas encore de périmètre. Il faudra qu'un **périmètre absent donne zéro accès**.
- **Une seule session active par compte** (SPEC F7, contrôles continus) : relève de l'étape 7.
- Les accueils étudiant et enseignant affichent encore les données de démonstration de l'étape 1.
- Pas de test au lecteur d'écran réel, ni sur un vrai téléphone Android en « Slow 3G ».
- La CI GitHub n'a pas encore tourné (dépôt sans remote).

## Verdict

Toutes les vérifications automatiques passent :
- backend : 125 tests, 99 % de couverture, aucune vulnérabilité ;
- frontend : 7 tests unitaires, build de 86,7 Ko gzip ;
- Playwright : 109 tests, avec audit axe sans violation.

Les points bloquants, hauts, moyens et importants des deux revues sont corrigés, avec un test chacun. Les critères du PLAN (« chaque rôle se connecte et arrive sur son accueil ; une route protégée refuse un mauvais rôle ») sont prouvés de bout en bout.

L'étape 2 sera terminée quand Boris aura confirmé la règle de gestion des comptes du personnel (§ 6).
