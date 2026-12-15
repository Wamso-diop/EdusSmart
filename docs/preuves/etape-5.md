# Preuve (version légère) — Étape 5 : classe virtuelle et présence automatique

Date : 15 décembre 2026. Version légère demandée par Boris : tests, captures et limites, sans revue de sécurité complète ni sous-agent de relecture.

**Statut : livré, sauf l'anneau de présence en direct.** Ce manque est voulu : DESIGN.md demande que la progression de la présence ne soit pas affichée. Les deux critères du plan sont remplis :
- les tests de présence passent ;
- en simulation, un étudiant actif 102 minutes sur 120 (85 %) est « présent », et un étudiant actif 100 minutes (83 %) est « absent » (`tests/test_presence.py::test_critere_du_plan_85_pourcent`).

## Décisions de Boris appliquées

- **Seuil de présence** : 85 % du temps réel de la séance, sans validation de l'enseignant (14/12).
- **Vidéo** : meet.jit.si en développement, un Jitsi installé sur le serveur de l'école au déploiement (14/12).
- **Justificatif** : une photo de 5 Mo au plus (15/12).
- **Alerte d'absences** : au-delà de 3 absences non justifiées dans un même EC, donc dès la 4ᵉ. Le paramètre est `SEUIL_ABSENCES=3` (15/12).
- **Supports de cours** : déposés par l'enseignant d'une séance de l'EC, 20 Mo au plus par PDF (15/12).

## Ce qui est livré

**Calcul de la présence** (`services/presence.py`, fonction pure écrite après ses tests) :
- La page du cours envoie un signal toutes les 30 s, horodaté par le serveur. Une coupure réseau n'est pas comptée.
- Un onglet caché plus de 2 min n'est pas compté pendant ce temps. Caché 2 min ou moins, il est compté.
- Un « Je suis là » sans réponse en 60 s retire le temps écoulé depuis la vérification précédente.
- Taux = minutes actives / durée réelle de la séance.
  - Statut « présent » à 85 % ou plus.
  - Statut « en retard » si l'étudiant est présent mais arrivé plus de 10 min après le début.
  - Statut « absent » sinon.
- Un scan du QR code compte l'étudiant présent jusqu'à la fin de la séance.

**Déroulement** (`services/deroulement.py`, migration `0008`) :
- L'enseignant démarre et termine la séance. Il entre dans la salle 10 min avant le début ; l'étudiant entre une fois la séance démarrée.
- Les présences sont calculées à la fin de la séance. Une séance oubliée est fermée automatiquement 30 min après sa fin prévue, par une tâche planifiée.

**WebSocket de séance** (`ws/seance.py`) :
- authentification dans les 5 s ;
- signaux trop rapprochés ignorés ;
- « Je suis là » à des instants aléatoires ;
- avis de compréhension ;
- annonce de la fin de séance.

**Salle de cours** (`/cours/:id`) :
- vidéo Jitsi intégrée, avec les boutons Démarrer, Terminer et Quitter ;
- message « Votre présence est comptée tant que cette page reste affichée » ;
- réponse aux « Je suis là » ;
- états hors connexion et fin de séance.

**Thermomètre de compréhension** :
- l'étudiant choisit Clair, À moitié ou Pas du tout ;
- l'enseignant ne voit que le total anonyme des avis des 10 dernières minutes.

**Panneau du cours** : 380 px à droite sur ordinateur, sous les commandes au téléphone, avec quatre onglets.
- **Questions** : posées par les étudiants et votées par la classe (une voix par étudiant, pas de vote pour sa propre question). Elles sont classées par votes, et l'enseignant les marque « répondues ».
- **Discussion** : messages des membres de la séance, ouverte pendant le cours et relisible après. L'enseignant est signalé comme « enseignant(e) ».
- **Supports** : l'enseignant de la séance dépose un PDF, et la classe le télécharge. Un nouveau dépôt sous le même titre crée une nouvelle version.
- **Participants** : un étudiant compte comme connecté si sa page a envoyé un signal dans les 75 dernières secondes.
  - L'enseignant voit toute la classe.
  - Un étudiant ne voit que les camarades connectés, pour ne pas exposer les absents.

**Séances en salle : QR code tournant** :
- le jeton change toutes les 30 s ;
- l'étudiant le scanne avec l'appareil photo ;
- s'il n'est pas connecté, il revient sur la page demandée après la connexion.

**Mes présences** (étudiant) : assiduité globale, détail par EC et par séance, et alerte rouge sur l'EC dès la 4ᵉ absence non justifiée.

**Justificatifs** (migration `0010`) :
- L'étudiant dépose une photo (JPEG, PNG ou WebP, 5 Mo au plus) pour une absence ou un retard.
- La scolarité accepte ou refuse avec un commentaire. Une fois accepté, la présence passe à « justifié », et c'est inscrit au journal d'audit.

**Alertes d'absences** (gestion) : la liste des étudiants au-delà du seuil, par EC, apparaît sous le bilan du Programme. Elle est limitée au périmètre de chacun.

**Sécurité des fichiers** (justificatifs et supports) :
- le type est vérifié par la signature du fichier, pas par son nom ;
- le nom est régénéré au hasard ;
- les fichiers sont stockés hors du dossier servi publiquement et sont lisibles seulement par les ayants droit, avec `Cache-Control: private, no-store` ;
- la taille est vérifiée côté serveur.

## Vérifications lancées

| Commande | Résultat |
|---|---|
| `uv run pytest --cov=app` | **299 tests réussis**, aucun échec (code de sortie 0), couverture globale 99 % |
| `services/presence.py`, `deroulement.py`, `comprehension.py`, `discussion.py`, `justificatifs.py`, `qr.py` | 100 % |
| `services/seances.py`, `ws/seance.py` | 99 % |
| `routers/seances.py` | 97 % |
| `services/supports.py` | 93 % (seule la suppression du fichier en cas d'échec de la base n'est pas couverte) |
| `uv run ruff check .`, `ruff format --check .` | aucune erreur, 98 fichiers formatés |
| `npx tsc -b`, `npx eslint .` | aucune erreur |
| `npx vitest run` | 12 tests réussis |
| `npm run build` | réussi ; script principal de 88 Ko gzip, sous le budget de 250 Ko |
| `alembic upgrade head` (base de développement) | version `0013` |

**Tests marquants :**
- **Présence** :
  - toute la séance ;
  - le critère 102/100 minutes ;
  - une coupure réseau ;
  - un onglet caché court puis long ;
  - un « Je suis là » manqué, y compris le premier ;
  - un retard ;
  - des signaux hors séance ou en double ;
  - aucun signal ;
  - le scan du QR code.
- **Accès**, avec un test par refus :
  - un étudiant d'une autre classe reçoit 404 sur la salle, la discussion, les questions, les supports et les participants ;
  - un étudiant ne peut ni déposer de support, ni marquer une question répondue ;
  - l'enseignant ne peut ni poser de question, ni voter ;
  - un justificatif n'est lisible que par son auteur et par la scolarité ;
  - les alertes sont refusées à l'enseignant, à l'étudiant et au responsable sans filière.
- **Fichiers** : faux PDF et fausse image refusés, fichier trop gros refusé (413), pas de fichier orphelin si la base refuse.
- **Thermomètre** : le total vu par l'enseignant ne contient aucun nom.

**Parcours vérifiés dans le navigateur** (scripts Playwright ponctuels, sans erreur JavaScript) :
- **Salle** : l'enseignante démarre, l'étudiante rejoint, puis la séance se termine et les présences sont calculées.
- **Panneau** :
  - un avis « À moitié » apparaît dans le thermomètre de l'enseignante ;
  - la discussion marche dans les deux sens ;
  - une question est posée, votée puis marquée répondue ;
  - la liste des participants est vue par l'enseignante et par l'étudiante ;
  - un support est déposé puis téléchargé.
- **QR code** : affiché par l'enseignante, scanné par l'étudiante.
- **Justificatif** : déposé par l'étudiante, puis accepté par la scolarité ; la séance passe en « justifié ».
- **Largeur** : la salle tient dans 360 px sans défilement horizontal. Un débordement causé par la vidéo a été corrigé.

## Captures

Dans `captures/etape-5/` :
- **Salle** : `classe-enseignant-1280.png` ;
- **Thermomètre** : `thermometre-etudiant-360.png`, `thermometre-enseignant-1280.png` ;
- **Questions** : `questions-etudiant-360.png`, `questions-enseignant-1280.png` ;
- **Discussion** : `discussion-etudiant-360.png`, `discussion-enseignant-1280.png` ;
- **Supports** : `supports-etudiant-360.png`, `supports-enseignant-1280.png` ;
- **Participants** : `participants-enseignant-1280.png` ;
- **QR code** : `qr-enseignant-1280.png`, `qr-scan-360.png` ;
- **Mes présences** : `mes-presences-360.png`, `mes-presences-1280.png` ;
- **Justificatifs** : `justifier-360.png`, `justificatifs-scolarite-360.png`, `justificatifs-scolarite-1280.png` ;
- **Alertes** : `alerte-etudiant-360.png`, `alertes-suivi-1280.png`. Les données de ces deux captures sont simulées dans le navigateur, sans être enregistrées en base.

## Limites connues

- **Anneau de présence en direct (PresenceRing du plan)** : pas fait, sur demande de Boris (DESIGN.md : « La progression de la présence n'est pas affichée »). L'étudiant voit seulement que sa présence est comptée tant que la page reste affichée.
- **Panneau mis à jour par relevés réguliers**, pas par le WebSocket :
  - toutes les 4 s pour la discussion ;
  - toutes les 5 s pour les questions ;
  - toutes les 15 s pour les participants et le thermomètre.

  C'est suffisant pour une classe. Ces relevés passeront par le WebSocket de séance si la charge l'exige.
- **Données en mémoire** : les avis du thermomètre et les « Je suis là » en attente sont gardés en mémoire. C'est correct avec un seul worker uvicorn, ce qui est la décision de déploiement. Un redémarrage du serveur pendant un cours les efface ; les signaux de présence, eux, sont en base.
- **Pas de sondage éclair** (SPEC F4) ni de limite de débit sur la discussion.
- **Supports** :
  - pas de suppression ;
  - pas d'accès en dehors d'une séance, depuis une page de l'EC ;
  - la table `Enseignement` n'est toujours pas utilisée, donc le droit de dépôt vient des séances de l'enseignant.
- **meet.jit.si** :
  - en développement, le service gratuit peut demander à l'enseignant de se connecter pour ouvrir la salle ;
  - la qualité dépend de ce service ;
  - le Jitsi de l'école est à installer au déploiement.
- **Liste des participants** : l'enseignant n'y figure pas, car il n'envoie pas de signal de présence.
- **Notifications** (alerte d'absences, décision sur un justificatif) : à l'étape 8. D'ici là, l'étudiant voit l'état dans Mes présences.
- **Mode sombre** : pas vérifié sur les écrans ajoutés le 15/12 (panneau, justificatifs, alertes). Ils n'utilisent que les jetons de DESIGN.md.
- **Pas de revue de sécurité complète ni de relecture par un sous-agent** (version légère). Les tests de bout en bout dans `e2e/` ne couvrent pas encore la salle.
