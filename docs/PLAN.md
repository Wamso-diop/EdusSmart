# Plan de développement — à donner à Claude Code étape par étape

Mode d'emploi : ouvre le dossier du projet dans Claude Code, copie le prompt d'une étape, laisse Claude Code travailler, vérifie les critères d'acceptation, fais un commit, puis passe à l'étape suivante. Ne donne jamais deux étapes d'un coup.

---

## Étape 0 — Squelette du projet

**Prompt :**
> Lis CLAUDE.md, docs/SPEC.md et docs/DESIGN.md. Crée le squelette du monorepo décrit dans CLAUDE.md : backend FastAPI (uv, SQLModel, Alembic, SQLite en WAL, config pydantic-settings, route /health) et frontend React + TypeScript + Vite + Tailwind v4 + shadcn/ui. Installe les dépendances listées. Ajoute un README avec les commandes. Ne code aucune fonctionnalité métier.

**Critères :** `/health` répond ; la page React s'affiche ; lint et tests passent.

## Étape 1 — Design system et coquille de l'application

**Prompt :**
> Utilise ton skill de design (frontend-design). Lis entièrement docs/DESIGN.md et suis sa section 5 « Méthode de travail imposée ». Commence uniquement par l'étape 1 : propose-moi trois directions vraiment différentes pour l'accueil étudiant mobile, avec le drapeau du Cameroun complet (bandes verticales et étoile) sur toute la largeur en haut. Respecte toutes les exigences de la section 2. Construis les trois versions, fais les captures Playwright à 360 px en clair et en sombre, montre-les-moi et attends mon choix avant d'aller plus loin.

**Critères :** trois directions distinctes ; drapeau exact et pleine largeur ; aucun élément rejeté de la section 2 ; après mon choix, la section « Système retenu » de DESIGN.md est remplie.

## Étape 2 — Authentification et rôles

**Prompt :**
> Implémente F1 de docs/SPEC.md : modèles Utilisateur, Role, UtilisateurRole ; login par matricule ou e-mail ; JWT d'accès + refresh en cookie httpOnly ; changement de mot de passe obligatoire au premier login ; dépendances FastAPI de contrôle de rôle et de périmètre ; import Excel des comptes ; écran de connexion soigné (mobile d'abord). Ajoute un script de seed avec un compte de chaque rôle. Écris les tests.

**Critères :** chaque rôle se connecte et arrive sur son accueil ; une route protégée refuse un mauvais rôle ; tests verts.

## Étape 3 — Référentiel et import de la grille

**Prompt :**
> Implémente F2 : modèles Cursus, Departement, Filiere, Semestre, Classe, UE, EC, UE_EC ; service d'import Excel de la grille avec mutualisation des EC par code ; écran de vérification qui liste les anomalies (codes mal formés, TH incohérent, crédits incohérents, doublons) avec correction en ligne avant publication ; navigation Département → Filière → Niveau → UE → EC. Écris des tests d'import avec un fichier d'exemple contenant volontairement des anomalies.

**Critères :** l'import d'un fichier de démonstration GIT crée les bons objets ; un EC partagé par deux filières n'existe qu'une fois ; les anomalies sont listées.

## Étape 3 bis — Inscription des étudiants et validation par le responsable de filière

Décision de Boris du 14/12/2026. Placée après l'étape 3 : l'étudiant choisit sa filière dans le référentiel, et le responsable de filière n'a accès qu'aux demandes de sa filière (périmètre).

**Prompt :**
> Implémente l'inscription libre de SPEC F1 : formulaire « Créer mon compte » sur la page de connexion (matricule, nom, prénom, e-mail, filière, niveau, mot de passe) ; compte en attente qui ne donne accès qu'à un écran « Compte en attente de validation » ; pour le responsable de filière, liste des demandes de sa filière avec validation ou refus motivé ; journal d'audit de chaque décision ; affectation du périmètre `resp_filiere` → filière. Écris les tests de chaque règle d'accès, refus compris.

**Critères :** un étudiant s'inscrit, ne voit aucun cours avant validation ; seul le responsable de sa filière peut valider ou refuser ; un responsable d'une autre filière est refusé ; un refus affiche son motif.

## Étape 4 — Emploi du temps et séances

**Prompt :**
> Implémente F3 : Enseignement, Seance, SeanceClasse ; création de séances par le chef de département avec détection de conflits ; vues jour/semaine ; report et annulation avec notification ; compteur d'heures réalisées par EC et type comparé à la grille. Côté étudiant, la JoinCard de l'accueil affiche la prochaine séance avec compte à rebours.

**Critères :** un conflit d'enseignant est refusé avec un message clair ; la JoinCard affiche la bonne séance.

## Étape 5 — Classe virtuelle et présence automatique

**Prompt :**
> Implémente F4 et F5 : page ClassRoom avec iframe Jitsi (@jitsi/react-sdk), démarrage/fin par l'enseignant ; WebSocket de séance pour heartbeat (30 s, Page Visibility API), check-ins « Je suis là » aléatoires, thermomètre de compréhension ; service de calcul de présence à la clôture avec les statuts et le seuil de la SPEC (85 %, sans validation de l'enseignant) ; PresenceRing en direct côté étudiant ; QR code tournant pour les séances en salle ; dépôt de justificatif. Écris d'abord les tests du calcul de présence (coupures, onglet caché, check-in manqué, retard), puis le code.

**Critères :** tests de présence verts ; en simulation, un étudiant actif 102 minutes sur 120 (85 %) est « présent », 100 minutes (83 %) est « absent ».

## Étape 6 — Transcription et IA

**Prompt :**
> Implémente F6 : service IA unique basé sur LiteLLM avec bascule Gemini → Mistral → Groq et gestion des erreurs 429 ; anonymisation (aucun nom ni matricule envoyé) ; transcription Web Speech API dans la ClassRoom de l'enseignant avec envoi des segments ; résumé à la clôture ; « Ce que j'ai raté » ; quiz flash de 3 questions validable d'un clic. Tout contenu IA s'affiche dans AIPanel avec l'animation de streaming de DESIGN.md.

**Critères :** une séance de test produit un résumé ; si Gemini échoue, Mistral prend le relais ; aucun nom n'apparaît dans les requêtes journalisées.

## Étape 7 — Contrôle continu et résultats

**Prompt :**
> Implémente F7 et F8 : banque de questions, QuizBuilder (dont génération IA depuis un PDF), QuizPlayer mobile (une question par écran, minuteur serveur, sauvegarde automatique, reprise après coupure, journal des sorties d'onglet), correction automatique, pré-notation IA des Q/R avec validation enseignant, publication des résultats, ResultCard animée (count-up, confettis si ≥ 14/20), statistiques par question, réclamations, export PV Excel, moyennes d'EC et d'UE pondérées par crédits. Tests sur le calcul des notes et des moyennes.

**Critères :** une coupure de 2 minutes pendant un CC ne fait perdre aucune réponse ; le PV exporté correspond aux notes affichées.

## Étape 8 — Tableaux de bord et notifications

**Prompt :**
> Implémente F9 et F10 : tableaux de bord par rôle (Recharts, données agrégées côté backend), liste des étudiants à risque (règles simples : absences, notes en baisse), notifications in-app et push PWA, rappels planifiés APScheduler, CommandPalette Ctrl+K.

**Critères :** chaque rôle voit uniquement son périmètre ; les rappels de 15 minutes partent.

## Étape 9 — PWA, performance et finitions

**Prompt :**
> Rends l'application installable (vite-plugin-pwa), mets en cache l'interface et les supports PDF consultés, mode hors ligne avec file d'attente des actions, budget de bundle < 250 Ko gzip, audit Lighthouse mobile ≥ 90 en performance et accessibilité, relecture de tous les textes selon le ton de DESIGN.md, revue des animations et de prefers-reduced-motion.

**Critères :** Lighthouse mobile ≥ 90 ; l'app s'ouvre sans réseau et affiche les dernières données.
