# Preuve — Étape 0 : squelette du projet

Date : 14 décembre 2026. Machine : Linux, Python 3.12.3, Node 22.23, uv 0.13.15.
Versions installées : FastAPI 0.168, SQLModel 0.0.50, SQLAlchemy 2.1, Pydantic 2.14, Vite 8.4, Playwright 1.66, TypeScript 5.9.

## Périmètre livré

| Exigence (plan approuvé) | Où | État |
|---|---|---|
| Squelette du monorepo selon CLAUDE.md | `backend/`, `frontend/` | fait |
| Configuration par `.env`, `.env.example` à jour | `backend/app/core/config.py`, `.env.example` | fait |
| `/health` (vivant) et `/ready` (base, sauvegardes, IA) | `backend/app/routers/health.py` | fait |
| En-têtes de sécurité (CSP stricte avec Jitsi, HSTS, nosniff, Referrer-Policy, Permissions-Policy) | `backend/app/core/security_headers.py`, `frontend/security-headers.conf` | fait |
| CORS limité à l'origine du frontend (désactivé en prod : même origine) | `backend/app/main.py` | fait |
| SQLite en WAL, `foreign_keys=ON` | `backend/app/core/db.py` | fait |
| Migrations Alembic testées en montée et en descente | `backend/alembic/` | fait |
| Logs JSON sans donnée personnelle | `backend/app/core/logging.py` | fait |
| Sauvegarde quotidienne + rotation + restauration testée | `backend/app/services/backup.py`, `scripts/` | fait |
| Client TypeScript généré depuis l'OpenAPI | `frontend/src/lib/api/` (`npm run gen:api`) | fait |
| Pipeline GitHub Actions (lint, types, tests, audits, build, e2e) | `.github/workflows/ci.yml` | écrit, **pas encore exécuté sur GitHub** |
| Lancement avec redémarrage automatique | `deploy/edusmart-backend.service` (systemd) | écrit, **pas installé sur un serveur** |
| Aucun style visuel | `frontend/src/styles/tokens.css` vide | respecté |

**Changement de décision en cours d'étape** : Docker, prévu au plan, a été retiré à la demande du porteur du projet. CLAUDE.md a été mis à jour en conséquence : backend par uvicorn avec un service systemd, frontend servi par le nginx de l'hôte.

## 1. Commandes lancées et résultats

### Backend

```
$ uv run ruff check . && uv run ruff format --check .
All checks passed!
27 files already formatted

$ uv run pytest --cov=app --cov-report=term-missing
35 passed in 2.19s
Name                           Stmts   Miss  Cover   Missing
app/core/config.py                36      0   100%
app/core/db.py                    20      0   100%
app/core/logging.py               35      0   100%
app/core/security_headers.py      24      0   100%
app/jobs/scheduler.py             16      0   100%
app/main.py                       37      1    97%   33
app/routers/health.py             52      0   100%
app/services/backup.py            76      2    97%   61-62
TOTAL                            296      3    99%

$ uv run coverage report --include='app/services/*' --fail-under=90
TOTAL                             76      2    97%        (code de sortie 0)

$ alembic upgrade head ; alembic downgrade base ; alembic upgrade head   (base neuve)
alembic upgrade head : OK
alembic downgrade base : OK
alembic upgrade head : OK

$ uv export --frozen --no-dev ... && uv run pip-audit --strict -r req.txt
No known vulnerabilities found
```

### Frontend

```
$ npm run gen:api && git diff --exit-code -- openapi.json src/lib/api/schema.d.ts
client TS : aucune dérive
$ npm run lint          -> aucune erreur
$ npm run typecheck     -> aucune erreur
$ npm test              -> 1 passed
$ npm run build && npm run size
assets/index-*.js : 68.7 Ko gzip
assets/index-*.css: 1.4 Ko gzip
Total initial : 70.0 Ko gzip (budget 250 Ko)
$ npm audit --audit-level=high   -> code 0 (aucune faille haute ou critique)
```

`npm audit` signale 4 failles **modérées**, toutes dans des outils de build qui ne sont jamais livrés aux navigateurs :

- `glob` et `minimatch`, via `workbox-build` (`vite-plugin-pwa`) ;
- `minimatch`, via eslint et openapi-typescript.

### Couverture des services métier

| Service | Couverture | Seuil |
|---|---|---|
| Sauvegarde / restauration (`app/services/backup.py`) | 97 % | 90 % |
| Présence, notes, import de grille, permissions | sans objet : étapes 2, 3, 5 et 7 | 90 % |

Les deux lignes non couvertes (`backup.py:61-62`) correspondent à une sauvegarde qui échoue au contrôle `integrity_check` juste après une copie réussie. C'est un cas difficile à provoquer en test.

## 2. Tests Playwright (bout en bout)

Les tests tournent sur une pile complète sans Docker : uvicorn, plus le build de production servi par `vite preview`. Les deux relaient `/api` comme nginx et appliquent les en-têtes de `security-headers.conf`.

```
$ npx playwright test
10 passed (10.9s)
```

| Parcours | 360 px | 1280 px |
|---|---|---|
| La page s'affiche, joint l'API, sans erreur console ni violation de CSP (clair) | ok | ok |
| Idem en mode sombre | ok | ok |
| API coupée : message clair, pas d'écran blanc | ok | ok |
| En-têtes de sécurité sur `/` et `/api/health` | ok | ok |
| `/api/ready` répond via le relais `/api` | ok | ok |

Captures (page brute et sans style, comme attendu avant l'étape 1) :

| | Clair | Sombre |
|---|---|---|
| 360 px | ![](captures/etape-0/accueil-mobile-360-light.png) | ![](captures/etape-0/accueil-mobile-360-dark.png) |
| 1280 px | ![](captures/etape-0/accueil-desktop-1280-light.png) | ![](captures/etape-0/accueil-desktop-1280-dark.png) |

Ce test a trouvé un défaut, corrigé depuis : une requête `/favicon.ico` en 404. Une icône vide est déclarée en attendant le design.

## 3. Disponibilité : sauvegarde et restauration réellement exécutées

Procédure du README rejouée sur l'hôte, backend lancé en `ENV=prod` (`$P` = dossier de test) :

```
$ uv run --frozen alembic upgrade head
$ curl -sS http://127.0.0.1:8001/ready
{"status":"degrade","base":true,"sauvegardes_ecriture":true,"derniere_sauvegarde_h":null,"ia_configuree":false,"avertissements":["aucune sauvegarde pour l'instant","aucune clé IA configurée : fonctions IA indisponibles"]}
$ sqlite3 $P/data/edusmart.db "CREATE TABLE preuve (v TEXT); INSERT INTO preuve VALUES ('avant sauvegarde');"
$ uv run --frozen python scripts/backup_now.py
$P/backups/edusmart-20261214-015623-183270.db
$ sqlite3 $P/data/edusmart.db "INSERT INTO preuve VALUES ('après sauvegarde'); SELECT * FROM preuve;"
avant sauvegarde
après sauvegarde
$ ls -l $P/backups $P/data
-rw------- 1 lontsie lontsie 16384 edusmart-20261214-015623-183270.db
-rw------- 1 lontsie lontsie 12288 edusmart.db
-rw------- 1 lontsie lontsie     0 edusmart.db.lock
-rw------- 1 lontsie lontsie 32768 edusmart.db-shm
-rw------- 1 lontsie lontsie 16512 edusmart.db-wal
# backend en marche : la restauration doit être refusée
$ uv run --frozen python scripts/restore.py $P/backups/edusmart-20261214-015623-183270.db
Échec : le backend utilise la base : l'arrêter avant de restaurer
# arrêt du backend
$ uv run --frozen python scripts/restore.py $P/backups/edusmart-20261214-015623-183270.db
Restauration ok. Ancienne base conservée : $P/data/edusmart.db.avant-restauration-20261214-015624-036189
$ sqlite3 $P/data/edusmart.db 'SELECT * FROM preuve;'
avant sauvegarde
```

Résultat :

- la base revient exactement à l'état de la sauvegarde ;
- la restauration est refusée tant que le backend tourne ;
- l'ancienne base est conservée avec ses fichiers WAL ;
- tous les fichiers sont en mode 600 ;
- les logs du backend sont en JSON.

La même procédure avait aussi réussi en conteneur avant le retrait de Docker. Cet essai a révélé deux défauts, corrigés et couverts par un test :

- des fichiers `.tmp-wal` et `.tmp-shm` orphelins restaient à côté de chaque sauvegarde ;
- une base créée par Alembic était en mode 644.

## 4. Revue de sécurité

`/security-review` **n'a pas pu tourner** : la commande compare la branche à `origin/HEAD`, et le dépôt n'a volontairement aucun remote (jamais de push). Comme le prévoit CLAUDE.md, l'outil équivalent a été utilisé : deux passes du sous-agent `security-auditor`, qui n'a pas écrit le code.

**Premier audit** : 0 critique, 0 haute, 4 moyennes, 6 basses. Tout ce qui s'applique à l'étape 0 a été corrigé :

| Constat | Correction |
|---|---|
| M1 : `X-Forwarded-For` falsifiable (contournement de la future limitation des tentatives) | nginx écrase l'en-tête avec `$remote_addr` ; uvicorn ne fait confiance qu'à `127.0.0.1` |
| M2 : `ENV` libre, `JWT_SECRET` vide accepté | `ENV` limité à `dev`, `test` ou `prod` ; secret ≥ 32 caractères obligatoire en prod ; clé aléatoire (jamais vide) ailleurs |
| M3 : port exposé sur toutes les interfaces | backend et nginx sur `127.0.0.1` ; TLS au reverse-proxy, documenté |
| M4 : base et sauvegardes lisibles par tous | fichiers en 600 (chmod au démarrage, `UMask=0077` systemd) |
| B1 : `/ready` pouvait renvoyer 500 | erreur interceptée, l'état passe à « dégradé » |
| B2 : CORS `*` possible | refusé par la validation ; pas de CORS en prod |
| B4 : réponses 500 sans en-têtes de sécurité | middleware le plus externe, qui intercepte l'exception |
| B6 : restauration possible à chaud | verrou `flock` tenu par le backend ; restauration refusée sinon |
| I1 : `.tmp` orphelin | supprimé en cas d'échec |
| I3 : partage d'écran Jitsi bloqué | `display-capture` autorisé pour 8x8.vc |
| I4 : chemin réel journalisé (matricules à venir) | on journalise le modèle de route (`/x/{matricule}`) |

**Contre-audit des corrections** : aucune régression critique, haute ou moyenne, et les 12 points sont confirmés corrigés. Ses deux constats bas ont été corrigés :

- `docker compose down -v` détruisait base et sauvegardes : le point est devenu sans objet avec le retrait de Docker ;
- paramètres SQL (matricules) dans les traces d'erreur : `hide_parameters=True`, prouvé par un test.

## 5. Relecture par un sous-agent (`code-reviewer`, n'a pas écrit le code)

**Première relecture : corrections demandées.**

- Bloquant : la stack Docker ne démarrait pas sur une machine neuve (dossiers montés appartenant à root). Le problème a d'abord été corrigé par des volumes nommés, puis il est devenu sans objet avec le retrait de Docker.
- Points importants, corrigés :
  - le `.env` racine n'était pas lu en dev ;
  - les tests dépendaient du `.env` local ;
  - `/docs` était cassé en dev par la CSP ;
  - plusieurs points mineurs.

**Relecture finale** (après le retrait de Docker) : « prête sur le code ». Elle a relancé 35 tests pytest et 10 tests Playwright, verts.

- Seul bloquant : l'absence de ce rapport.
- Deux points importants, corrigés dans le README : Python 3.12 téléchargé par uv hors de `/opt/edusmart`, et dossier `/var/www/edusmart` jamais créé.
- Points mineurs corrigés : parseur d'en-têtes qui échoue franchement, titre du test e2e, CLAUDE.md harmonisé, avertissement sur le propriétaire de la base.

## 6. Ce qui reste à faire et limites connues

**À vérifier par le porteur du projet :**

- **La CI n'a jamais tourné sur GitHub.** Chaque commande a été rejouée en local. Elle ne sera prouvée qu'au premier push, que vous ferez vous-même.
- **Le service systemd et le site nginx n'ont pas été installés sur un serveur.** Seule la syntaxe a été vérifiée (`systemd-analyze verify`). Le redémarrage automatique n'est donc pas prouvé.

**Reporté à une étape ultérieure :**

| Sujet | Étape |
|---|---|
| Réduire la réponse publique de `/ready` au seul `status` (le détail sera réservé à l'admin) | 2 |
| Limitation des tentatives et verrouillage, cookie de refresh `HttpOnly`/`Secure`/`SameSite=Strict` | 2 |
| `X-Forwarded-Proto` vaudra `http` derrière le reverse-proxy TLS : à reprendre du proxy (cookie `Secure`, redirections) | 2 |
| `set_real_ip_from` à configurer dès que l'adresse du reverse-proxy de l'école sera connue | 2 |
| CSP par nonce ou hash : sonner et Radix injectent des balises `<style>` | 1 |
| Domaines Jitsi complets dans la CSP ; vérification de l'origine des WebSockets | 5 |
| Épinglage des images et des actions CI par empreinte ; Dependabot | 9 |
| Sauvegarde hors site et chiffrée. La rotation garde 14 fichiers : une corruption logique non détectée pendant 14 jours évincerait toutes les bonnes copies | mise en production |

**Limites connues :**

- Le planificateur de sauvegarde tourne dans le process web : un seul worker uvicorn. Un second backend sur la même base refuse de démarrer, grâce au verrou.
- En dev, la clé JWT change à chaque redémarrage si `JWT_SECRET` est vide.
- Le domaine Jitsi est écrit en dur dans `security-headers.conf`. Il faut le changer aussi à cet endroit si `JITSI_DOMAIN` change.
- `Logo.png` (logo EduSmart) est présent à la racine, non suivi par git. Son usage relève du design de l'étape 1.

## Verdict

Les cinq exigences de la « Définition de terminé » sont remplies pour ce qui s'applique à l'étape 0, avec deux réserves : la CI n'a pas tourné sur GitHub, et l'installation systemd et nginx n'a pas été faite sur un serveur réel. Les deux dépendent de votre push et du serveur de l'école.
