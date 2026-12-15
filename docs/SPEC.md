# Spécification fonctionnelle — EduSmart V1

## Contexte et contraintes

- Établissement : ENSPD (Université de Douala). Toute l'école à terme ; pilote GIT.
- Utilisateurs majoritairement sur smartphone Android, connexion mobile instable, forfaits limités.
- V1 sans cloud : pas d'enregistrement vidéo, pas de replay, pas de téléchargement de vidéos. Les supports (PDF) sont stockés sur le serveur de l'école.
- IA via offres gratuites (Gemini, Mistral, Groq) derrière LiteLLM. Transcription dans le navigateur de l'enseignant.

## Rôles

| Rôle | Droits principaux |
| --- | --- |
| etudiant | Ses cours, ses présences, ses CC, ses notes, tuteur IA |
| delegue | Étudiant + annonces de classe, signalements |
| enseignant | Ses EC : séances, supports, CC, correction |
| resp_filiere | Lecture de toute la filière, **validation des inscriptions** des étudiants de sa filière, validation des notes avant publication |
| chef_departement | Tout le département, emploi du temps |
| scolarite | Référentiel, import de grille, inscriptions, justificatifs, PV |
| admin | Comptes, paramètres, journal d'audit, réglages IA |

Un utilisateur peut avoir plusieurs rôles (table de liaison).

## Fonctionnalités V1

### F1 — Comptes et connexion
- Connexion par matricule ou e-mail + mot de passe ; JWT d'accès (15 min) + jeton de rafraîchissement (30 jours, cookie httpOnly).
- **Inscription libre des étudiants** (décision du 14/12/2026) : l'étudiant crée lui-même son compte avec matricule, nom, prénom, e-mail, filière, niveau (**niveaux 1 et 2 : tronc commun**, sans filière ; **niveaux 3 à 5 : filière** de spécialité) et un mot de passe qu'il choisit (10 caractères minimum, ni courant ni contenant le matricule). Le compte est alors **en attente** : l'étudiant peut se connecter, mais ne voit qu'un écran « Compte en attente de validation », aucun cours.
- **Validation par le responsable de filière** : le `resp_filiere` de la filière choisie voit la liste des demandes, puis **valide** (le compte ouvre l'accès aux cours de sa filière et de son niveau) ou **refuse** avec un motif, que l'étudiant lit à sa connexion suivante. Chaque décision est inscrite au journal d'audit.
- **Comptes du personnel** (enseignants, responsables, scolarité, administrateurs) : créés par l'administrateur (import Excel ou un par un) avec un mot de passe provisoire ; premier login : changement de mot de passe obligatoire.
- **Mot de passe oublié** : la scolarité (étudiants, délégués) ou l'administrateur (personnel) donne un mot de passe provisoire après avoir vérifié l'identité.

### F2 — Référentiel académique (grille de l'ENSPD)
- Hiérarchie : Cursus → Département → Filière → Niveau/Semestre → UE → EC.
- Import Excel de la grille (une ligne par EC : département, filière, niveau, semestre, centre d'intérêt, code UE, intitulé UE, crédits UE, code EC, intitulé EC, CM, TD, TP, TPE, TH, crédits EC).
- Écran de vérification avant publication : signale codes mal formés (`EPD-TC0` vs `EPD-TCO`, espaces), TH ≠ CM+TD+TP+TPE, crédits d'UE ≠ somme des crédits d'EC, doublons.
- **Mutualisation** : un même code d'EC rattaché à plusieurs filières = une seule entité EC liée à plusieurs classes.

### F3 — Emploi du temps et séances
- Une séance = un EC + un type (CM/TD/TP) + une ou plusieurs classes + date/heure + mode (en ligne / salle / hybride).
- Détection de conflits (enseignant, classe, salle). Report/annulation avec notification.
- Compteur d'heures réalisées par EC et par type, comparé à la grille.

### F4 — Classe virtuelle
- Bouton « Rejoindre » actif 10 min avant ; iframe Jitsi avec le nom de l'utilisateur ; l'enseignant démarre et termine la séance (heures réelles enregistrées).
- Panneau : chat, questions votées, participants, supports de l'EC.
- Thermomètre de compréhension (WebSocket) ; sondage éclair.

### F5 — Présence automatique
- Heartbeat toutes les 30 s (WebSocket) tant que la page de cours est visible (Page Visibility API). Onglet caché > 2 min = temps non compté.
- 2 à 3 « Je suis là » aléatoires par séance, 60 s pour répondre ; un oubli retire le temps depuis la vérification précédente.
- Calcul à la clôture : `taux = minutes actives / (fin réelle − début réel) × 100`.
- Statuts, attribués automatiquement sans validation de l'enseignant (décision de Boris, 14/12/2026) : présent (≥ 85 %), en retard (≥ 85 % mais arrivé > 10 min après le début), absent (< 85 %), justifié (justificatif accepté). Seuil paramétrable.
- Séances en salle : QR code tournant (nouveau jeton toutes les 30 s), scanné depuis l'app.
- Justificatifs : photo déposée, traitée par la scolarité. Alerte au-delà de N absences par EC.

### F6 — Transcription et résumés IA
- L'enseignant active la transcription (Web Speech API, `fr-FR`) ; segments horodatés envoyés au backend.
- À la clôture : résumé en 5 à 10 points + notions clés + questions posées, publié dans l'EC et envoyé aux absents.
- « Ce que j'ai raté » : à l'arrivée tardive ou après une coupure, résumé des segments manqués.
- Quiz flash de fin de cours : 3 questions générées, validées d'un clic par l'enseignant.

### F7 — Contrôle continu
- Types : QCM une réponse, QCM multiple (points négatifs optionnels), vrai/faux, réponse courte (texte ou numérique avec tolérance), Q/R rédigée.
- Banque de questions par EC (chapitre, difficulté) ; génération IA depuis un support PDF.
- Paramètres : ouverture, durée, tentatives, barème, mélange questions/réponses, tirage aléatoire par étudiant.
- Côté étudiant : sauvegarde automatique de chaque réponse, minuteur côté serveur, reprise après coupure.
- Correction : automatique pour les types fermés ; Q/R pré-notées par l'IA (note + justification) puis validées par l'enseignant.
- Anti-triche : changements d'onglet journalisés et signalés, une seule session active par compte.

### F8 — Résultats
- Publication contrôlée par l'enseignant (option : validation du responsable de filière).
- Étudiant : note, correction, position vs moyenne, chapitres à revoir.
- Plusieurs tentatives : **la meilleure note compte** (décision de Boris, 15/12/2026). Position, moyenne et histogramme se calculent sur la note retenue de chaque étudiant.
- Enseignant : moyenne, médiane, histogramme, taux de réussite par question.
- Réclamation en ligne par question. Export PV Excel au format scolarité.
- Moyennes : note d'EC, moyenne d'UE pondérée par les crédits des EC, UE validée si ≥ 10.

### F9 — Tableaux de bord
- Étudiant « Aujourd'hui », Enseignant « Mes EC », Responsable/Chef de département (assiduité, résultats, heures, étudiants à risque), Scolarité, Admin. Interfaces conçues selon `DESIGN.md`.

### F10 — Notifications
- In-app + push (PWA) en V1 ; WhatsApp/SMS en V2. Rappel 15 min avant un cours, CC publié, note publiée, seuil d'absences.

## Modèle de données (SQLModel)

```
Cursus(id, code, nom)
Departement(id, cursus_id, code, nom)
Filiere(id, departement_id, code, nom)
Semestre(id, numero, niveau, annee_academique)
Classe(id, filiere_id, niveau, annee_academique, libelle)          # ex. GL niveau III 2026-2027
UE(id, code, intitule, credits, centre_interet, filiere_id, semestre_numero)
EC(id, code UNIQUE, intitule, cm, td, tp, tpe, th, credits)
UE_EC(ue_id, ec_id)                                                 # mutualisation
Utilisateur(id, matricule UNIQUE, email, nom, prenom, mot_de_passe_hash, actif, doit_changer_mdp,
            inscription_statut[en_attente|valide|refuse], filiere_id, niveau, inscription_decidee_par, inscription_decidee_le, motif_refus)
Role(id, code) ; UtilisateurRole(utilisateur_id, role_id, perimetre_type, perimetre_id)
Inscription(etudiant_id, classe_id)
Enseignement(enseignant_id, ec_id, classe_id, type)                # qui enseigne quoi à qui
Seance(id, ec_id, type, debut_prevu, fin_prevue, debut_reel, fin_reelle, mode, salle, statut, jitsi_room)
SeanceClasse(seance_id, classe_id)
Heartbeat(id, seance_id, etudiant_id, horodatage, visible)
CheckIn(id, seance_id, etudiant_id, envoye_a, repondu_a)
Presence(id, seance_id, etudiant_id, minutes_actives, taux, statut, arrive_a, valide_par, source)
Justificatif(id, etudiant_id, seance_id, fichier, statut, traite_par)
TranscriptSegment(id, seance_id, debut_s, fin_s, texte)
ResumeIA(id, seance_id, contenu_md, modele, valide_par, publie_a)
Question(id, ec_id, chapitre, difficulte, type, enonce, bareme, tolerance, genere_par_ia, auteur_id)
Choix(id, question_id, texte, correct)
Evaluation(id, ec_id, titre, ouverture, duree_min, tentatives, melange, tirage_n, statut, publie_resultats)
EvaluationQuestion(evaluation_id, question_id, ordre, points)
Tentative(id, evaluation_id, etudiant_id, debut, fin, note, statut, nb_sorties_onglet)
Reponse(id, tentative_id, question_id, valeur_json, points, note_ia, justification_ia, valide_par)
Reclamation(id, reponse_id, message, statut, reponse_enseignant)
Support(id, ec_id, titre, fichier, taille, version, depose_par)
Annonce(id, auteur_id, perimetre_type, perimetre_id, titre, contenu, importante)
Notification(id, utilisateur_id, type, titre, lien, lue, cree_a)
AuditLog(id, acteur_id, action, objet_type, objet_id, avant_json, apres_json, horodatage)
```

## Critères de qualité

- Accueil étudiant affiché en < 2 s sur Android d'entrée de gamme en 3G.
- Aucune perte de réponse de CC lors d'une coupure de 2 minutes.
- Calcul de présence couvert par des tests (coupures, onglet caché, check-ins manqués, retard).
