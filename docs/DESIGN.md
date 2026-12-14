# Brief de design EduSmart

Ce document s'adresse au skill de design (frontend-design) de Claude Code. Il fixe les exigences ; les choix esthétiques (palette complète, typographie, mise en page, mouvement) sont à proposer par le skill puis à valider par le porteur du projet, Boris.

Les premières pistes proposées (bleu-violet générique, « cahier corrigé », « Ndop », « tableau noir », « Indigo et tricolore », IBM Plex Sans, Libre Franklin, Noto Sans, Unbounded, Atkinson Hyperlegible) ont été **refusées**. Ne pas les reproposer.

Refusées aussi (14 décembre 2026) : « Le courant du Wouri » (journée en bande horizontale, Bricolage Grotesque), « Le cadran » (logo transformé en jauge de présence, Onest), « Le tableau des départs » (panneau de gare, Instrument Sans). Raisons données par Boris : formes bizarres, polices et couleurs qui ne plaisent pas, pas d'allure d'application, rendu générique.

### Ce que Boris veut (14 décembre 2026)

- Une plateforme web (SaaS) pour l'ENSPD seule, conçue mobile d'abord, avec une vraie allure d'application : navigation, structure, finitions.
- Impression **institutionnelle et prestigieuse** ; personne ne doit pouvoir imaginer qu'une IA l'a faite.
- Couleurs de départ : celles du logo EduSmart (`Logo.png`) : encre `#0D2F34` et cyan `#35BBD0`, avec une nuance ajoutée si elle les sublime.
- Références citées : chariow.com (grand titre serif, beaucoup de blanc, un accent franc, boutons nets), mozilladatacollective.com (titres très affirmés, couleur d'accent assumée, vraies photos), Coursera / Udemy, Notion / Linear.

## 1. Le produit

EduSmart est la plateforme de cours en ligne de l'École Nationale Supérieure Polytechnique de Douala (ENSPD, Université de Douala, Cameroun) : cours en direct, présence automatique (règle des 85 %), contrôles continus en ligne, résultats, résumés de cours par l'assistant IA. Elle sert toute l'école : 12 départements, 33 filières.

- **Utilisateurs** : étudiants (18 à 25 ans, majoritairement sur smartphone Android d'entrée de gamme, connexion instable), enseignants, responsables pédagogiques, scolarité.
- **Travail principal de l'interface** : dire en un coup d'œil ce qu'il faut faire maintenant (rejoindre un cours, passer un CC, voir une note) et le faire en un geste.
- **Sentiment recherché** : une plateforme sérieuse et fière, qui appartient à une grande école camerounaise. Pas une startup, pas un template.

## 2. Exigences fermes

### Le drapeau

- Le drapeau du Cameroun occupe **toute la largeur en haut de la plateforme**, sur toutes les pages.
- C'est un vrai drapeau : trois bandes **verticales** égales (vert à gauche, rouge au centre, jaune à droite) et **l'étoile jaune à cinq branches** au centre de la bande rouge.
- Couleurs officielles : vert `#007A5E`, rouge `#CE1126`, jaune `#FCD116`. Sources : [Wikipedia, Flag of Cameroon](https://en.wikipedia.org/wiki/Flag_of_Cameroon), [CIA World Factbook](https://www.cia.gov/the-world-factbook/about/archives/2022/countries/cameroon/flag).
- Hauteur à proposer par le skill (assez haute pour que l'étoile se lise nettement sur mobile). Le skill peut proposer une façon plus élégante de l'intégrer (par exemple le drapeau qui se réduit au défilement), à condition qu'il reste un drapeau complet, sur toute la largeur.
- Le drapeau est une identité, pas une palette : le reste de l'interface n'a pas à être vert-rouge-jaune.

### Ce que Boris a explicitement rejeté

- Les **surtitres** : petites lignes au-dessus d'un titre (« Résultat publié », « Lundi 15 décembre », « Prochain cours »…). Une information de contexte va dans la phrase ou sous le titre, jamais au-dessus. Exception validée par Boris le 14/12/2026 : la ligne de **statut** du bloc fort (icône + état en cyan, ex. « Salle ouverte, début dans 8 min ») reste au-dessus du titre, car c'est un état qui change, pas une étiquette.
- Les **barres verticales** devant un texte (citation, note de l'assistant…).
- Les **étiquettes colorées en pastille** pour les statuts (« Présent », « En cours », « Absent ») : leurs couleurs font « IA ».
- Tout ce qui ressemble à un site généré par IA : dégradés décoratifs, bleu-violet, icône d'étincelles pour l'IA, cartes identiques avec la même ombre grise, MAJUSCULES espacées, métadonnées séparées par des points médians, flèche « → » sur les boutons, police monospace pour de petites étiquettes, un mot du titre mis en couleur, numérotation 01/02/03 décorative, fond crème + titre serif + accent terracotta, fond noir + accent vert acide.
- Les polices déjà refusées (section d'introduction), ainsi qu'Inter, Poppins, Montserrat, Roboto.

### Contraintes techniques et d'accès

- React + Tailwind v4 ; composants Radix (shadcn/ui) autorisés mais **entièrement restylés** : le style par défaut de shadcn ne doit jamais être reconnaissable.
- Polices auto-hébergées (@fontsource), libres de droits, avec un excellent rendu des accents français.
- Mobile d'abord (360 px), puis desktop (1280 px). Mode clair et mode sombre.
- Contraste WCAG AA minimum, cibles tactiles de 44 px, focus clavier visible, `prefers-reduced-motion` respecté.
- Légèreté : pas de grosse image décorative, animations limitées à `transform` et `opacity`.

## 3. Matière camerounaise disponible

Le skill peut puiser dans ces sources pour donner vie au projet, avec retenue (une ou deux références bien choisies valent mieux que dix) :

| Élément | Sources |
| --- | --- |
| Ndop, tissu indigo des Grassfields (bandes cousues, réserve blanche) | [237online](https://www.237online.com/tissu-ndop-ce-que-ce-textile-dit-du-cameroun/), [Le360](https://afrique.le360.ma/culture/cameroun-les-tissus-traditionnels-vitrine-de-tous-les-peuples_6PGNGSDJK5E5NHDI2QJ5IEX4NI/), [Minneapolis Institute of Art](https://collections.artsmia.org/art/24936/royal-cloth-bamileke) |
| Toghu, velours noir brodé de Bamenda | [Journal du Cameroun](https://fr.journalducameroun.com/grassfields-en-majeste-le-toghu-sacre-sinvite-au-coeur-du-rite/) |
| Écriture bamoum du roi Njoya | [Noto Sans Bamum sur Fontsource](https://fontsource.org/fonts/noto-sans-bamum/about) |
| Logo de l'Université de Douala | Abeille et alvéoles de ruche (page de garde des documents officiels) |
| Douala | Le fleuve Wouri, le pont sur le Wouri, le campus de l'ENSPD (photos réelles uniquement) |

Règles de respect : ne pas copier les motifs royaux du ndop (grands cercles à croix, losange central) ; ne pas utiliser de signes bamoum sans en connaître le sens ; ne pas intégrer le logo de l'Université sans autorisation ; aucune photo de banque d'images.

## 4. Écrans à concevoir en premier

1. Connexion (matricule + mot de passe).
2. Accueil étudiant : le cours ou CC du moment, la journée, la présence du mois.
3. Salle de cours en direct (vidéo Jitsi + présence en temps réel).
4. Passage d'un CC (une question par écran, minuteur).
5. Résultat d'un CC (note, position dans la classe, points à revoir, conseil de l'assistant).
6. Accueil enseignant (séances du jour, copies à valider).

Contenu réel à utiliser : codes et intitulés d'EC de l'ENSPD tirés de `docs/referentiel/grilles-enseignements-enspd.pdf` (ex. EPD-GIT-3011 Réseaux LAN, EPD-GIT-3031 Programmation pour bases de données (langage SQL)), noms d'enseignants plausibles, heures de Douala. Jamais de « Lorem ipsum ».

## 5. Méthode de travail imposée

1. **Proposer trois directions vraiment différentes** pour l'écran d'accueil étudiant mobile, chacune avec : 4 à 6 couleurs nommées (hex), une police (ou deux nettement distinctes) et la raison du choix, un schéma ASCII de la mise en page, l'élément mémorable unique de la direction.
2. Relire chaque direction contre la section 2. Si une direction ressemble à ce qu'on ferait pour n'importe quel site, la remplacer et dire pourquoi.
3. Construire les trois versions de l'accueil, faire des captures Playwright à 360 px (clair et sombre), les **montrer à Boris** et attendre son choix. Ne rien construire d'autre avant.
4. Une fois la direction choisie : écrire la section « Système retenu » en bas de ce fichier (tokens de couleur, polices, échelle typographique, espacements, rayons, mouvement, composants), puis concevoir les autres écrans.
5. Après chaque écran : captures à 360 px et 1280 px, clair et sombre ; comparer à la section 2 ; corriger ; retirer un ornement de trop ; montrer à Boris.

## Système retenu

Validé par Boris le 14 décembre 2026 sur la maquette de l'accueil étudiant (« c'est mieux, continue aux autres écrans »). Source de vérité des valeurs : `frontend/src/styles/tokens.css`. Maquettes de référence : `frontend/src/prototypes/` (`?maquette=accueil`, `?maquette=connexion`).

### Idée

Une plateforme d'école, sobre et fière : fonds froids presque blancs, encre du logo pour le texte, **un seul bloc fort par écran** (encre en clair, encre éclaircie en sombre) qui porte l'action du moment. Le cyan du logo sert aux actions et aux repères, jamais au texte sur fond clair. Typographie de Mozilla Data Collective : titres gras et serrés, texte calme.

### Couleurs

| Token | Clair | Sombre | Rôle |
| --- | --- | --- | --- |
| `--encre` | `#0D2F34` | `#0D2F34` | Logo, bouton principal en clair, fonds du bloc fort |
| `--cyan` | `#35BBD0` | `#35BBD0` | Logo, bouton « Rejoindre », jauges, repère « maintenant » |
| `--cyan-profond` | `#16707E` | `#74D1DF` | Nuance ajoutée : liens et icônes actives (texte AA) |
| `--cyan-pale` | `#E2F4F7` | `#12393F` | Fond de l'onglet actif, pastilles d'icône, piste des jauges |
| `--page` | `#F4F6F6` | `#08191C` | Fond de page |
| `--surface` | `#FFFFFF` | `#0E252A` | Cartes, menu, champs |
| `--texte` / `--texte-2` | `#0D2F34` / `#52696D` | `#E9F1F2` / `#9CB6BB` | Texte principal / secondaire |
| `--trait` / `--survol` | `#DFE6E7` / `#EEF2F2` | `#1D3A40` / `#143238` | Bordures 1 px / survol |
| `--trait-champ` | `#7D9195` | `#557A81` | Bord des champs et contrôles (≥ 3:1, WCAG 1.4.11) ; aussi `--graphe-neutre` en clair |
| `--succes` / `--danger` | `#0F7A55` / `#B42318` | `#5FD3A5` / `#FF9E94` | Présence validée / erreurs (icône + texte, jamais en pastille) |
| `--bloc`, `--bloc-texte`, `--bloc-texte-2` | `#0D2F34`, blanc, `#A7D6DE` | `#113A41`, blanc, `#A7D6DE` | Bloc fort |
| Drapeau | `#007A5E`, `#CE1126`, `#FCD116` | identiques | Drapeau uniquement |

### Typographie

- **Mozilla Headline** (variable, 200–700) : titres, chiffres, horaires. Gras 650–700, interlettrage −0,02 à −0,04 em, interlignage 1 à 1,1.
- **Mozilla Text** (variable) : tout le reste, 15 px, interlignage 1,5 ; 16 px dans les champs (pas de zoom iOS).
- Le zéro barré des deux polices est assumé (signature de la famille).
- Échelle : 12 / 13 / 14 / 15 / 18 (titre de carte) / 20 (valeur) / 30–40 (titre du bloc fort) / 32–48 (titre de page) / 42–46 (grand chiffre).

### Formes et espacements

- Rayons : 8 px (petits éléments), 10 px (boutons, champs), 14 px (cartes), 16–18 px (bloc fort). Pas de pilule.
- Cartes : bordure 1 px `--trait`, **aucune ombre**. Hiérarchie par la taille, le bloc fort et la typographie, pas par les ombres.
- Espacements : 4, 8, 14, 18, 20, 24, 28 px ; marges de page 16 px (téléphone), `clamp(28px, 3vw, 56px)` (ordinateur), contenu jusqu'à 1640 px.
- Cibles tactiles ≥ 44 px ; boutons 48 px de haut.

### Icônes

Phosphor (`@phosphor-icons/react`) : trait « regular » partout, « fill » pour l'élément actif du menu et pour les confirmations. Tailles 16 / 20 / 22–24 px. Lucide n'est plus utilisé.

### Coquille

- Drapeau pleine largeur en haut de chaque page (32 px sur téléphone, 28 px sur ordinateur). **Exception : la page de connexion n'a pas de drapeau** (demande de Boris, 14 décembre 2026) ; elle s'ouvre sur un bandeau encre avec le logo et le nom de l'école en très grand (Mozilla Headline 700, 40–60 px sur 4 lignes sur téléphone, 5,6 vw sur 2 lignes sur ordinateur), en entier et lisible ; la carte du formulaire mord seulement sur la marge basse du bandeau. La carte contient le seul formulaire de connexion (matricule ou e-mail, mot de passe, « Mot de passe oublié ? » qui renvoie vers la scolarité). Pas d'activation par e-mail (décision du 14/12/2026) : le premier accès se fait avec le mot de passe provisoire remis par la scolarité, puis l'écran « Choisissez votre mot de passe » (même cadre) l'impose.
- Téléphone : barre supérieure collante (logo, recherche, notifications) et cinq onglets en bas (Accueil, Cours, Planning, CC, Notes).
- Ordinateur (≥ 1024 px) : menu latéral de 256 px (logo, six entrées, profil en bas), barre de recherche avec raccourci Ctrl K.
- Grand écran (≥ 1440 px) : on remplit la largeur avec de l'information utile (fiche de la séance, frise de la journée), jamais avec du vide ni de la décoration.

### Composants

- **Bloc fort** : statut en cyan avec icône, titre Headline, une ligne de contexte, bouton principal cyan + bouton secondaire en contour ; fiche 2 × 2 (icône dans un carré, libellé, valeur) sur grand écran.
- **Carte** : titre 18 px à gauche, lien d'action à droite (« Détail › ») ; contenu ; texte d'appui en `--texte-2`.
- **Liste de séances** : heure de début en Headline, heure de fin dessous ; intitulé, puis « type, enseignant, mode » ; état en icône + texte (coche verte « Présente », horloge « Dans 8 min »).
- **Frise de la journée** : lignes d'heures, blocs à deux lignes (intitulé, horaire + icône d'état), repère « maintenant » avec son heure.
- **Chiffre clé** : grand chiffre Headline + unité réduite ; jauge fine (repère de seuil seulement si une règle de l'école le fixe).
- **Champ** : libellé au-dessus, 48 px, bordure 1 px, focus 3 px `--focus` ; erreur = bordure `--danger` + encadré d'alerte avec icône au-dessus des champs.
- **Boutons** : encre plein (action principale d'une carte), cyan (action du bloc fort), contour (`m-btn--contour`, sur le bloc encre seulement), trait (`m-btn--trait`, action secondaire sur une surface claire, contour `--trait-champ`), icône seule 44 × 44 avec `aria-label`.

### Mouvement

Uniquement `transform` et `opacity` : appui des boutons `scale(0.98)` en 120 ms, survols en 120 ms, courbe `cubic-bezier(0.2, 0, 0, 1)`. Pas d'entrée animée des sections. Tout est coupé par `prefers-reduced-motion`.

### Écrans

| Écran | État | Maquette |
| --- | --- | --- |
| Accueil étudiant | validé (14 déc.) | `?maquette=accueil` |
| Connexion et premier mot de passe | validé (14/12/2026) ; écran réel à l'étape 2 | `/connexion`, `/premier-mot-de-passe` |
| Comptes (scolarité, administrateur) | étape 2 | `/` avec un compte scolarité ou admin |
| Passage d'un CC | validé (14/12/2026) | `?maquette=cc`, `&q=multiple`, `&q=redigee`, `&etat=hors-ligne`, `&etat=remise`, `&etat=questions` |
| Résultat d'un CC | validé (14/12/2026) | `?maquette=resultat` |
| Salle de cours en direct | validé (14/12/2026) | `?maquette=salle`, `&etat=main`, `&etat=reactions`, `&etat=verification`, `&etat=sondage`, `&etat=video-hs`, `&section=discussion\|participants\|supports` |
| Accueil enseignant | validé (14/12/2026) | `?maquette=enseignant` |

**Passage d'un CC** : mode concentré, sans menu ni onglets (le drapeau reste). Barre du haut : intitulé du CC, état d'enregistrement (« Réponses enregistrées » ou « En attente du réseau ») ; dessous, une barre à 20 segments (répondue en plein, en cours en cyan, vide en gris). La question est posée sur une **copie** blanche : « Question 7 sur 20 » et le type de question, bouton « Y revenir », énoncé en 18–21 px, code en police à chasse fixe (seul usage autorisé), choix repérés par une lettre A, B, C… (touches du clavier A à D ; la lettre choisie passe en cyan profond avec une coche), pied de copie avec « Précédente » et « Suivante ». **Le minuteur est le bloc fort** : sur ordinateur, bloc encre en haut de la colonne de droite (chiffre Headline 52 px, « restantes sur 45 minutes », jauge cyan du temps restant), puis la grille des 20 questions et « Remettre ma copie » ; sur téléphone, minuteur plein encre dans la barre, barre fixe en bas (précédente, grille en feuille glissante, suivante). Remise confirmée par une boîte de dialogue native qui liste les questions sans réponse. Hors connexion : bandeau explicatif, on continue de répondre.

**Résultat d'un CC** : la note en bloc fort (Headline 76–104 px, « Note validée par … » : jamais de note publiée sans validation), sous elle trois repères séparés par des filets (position, moyenne de la classe, meilleure note). Histogramme des notes de la classe par tranches de 2 points : barres de contexte `--graphe-neutre`, tranche de l'étudiant en `--cyan-profond` étiquetée « Vous », trait pointillé de la moyenne, infobulle au survol, tableau équivalent pour les lecteurs d'écran (palette validée avec le script du skill dataviz, clair et sombre). Points par chapitre en jauges. « Questions à revoir » : liste cliquable (numéro, sujet, points). « Conseil de l'assistant » : carte cyan pâle avec une icône de bulle (pas d'étincelles, pas de barre latérale), et la mention qu'il est rédigé sans nom ni matricule et ne change pas la note.

**Salle de cours en direct** : mode concentré (drapeau, pas de menu). Barre : intitulé et enseignant, « En direct depuis 10:31 », nombre de participants. La scène vidéo (iframe Jitsi, sa propre barre masquée) porte le nom de l'enseignant et la **vignette de l'étudiant** en incrustation (initiales, micro coupé, main levée). **Question en direct** : bandeau « M. Tchakounté répond à la question de Brice » sur la vidéo (ordinateur) ou juste dessous (téléphone). **Barre de commandes** qui pilote Jitsi : micro, caméra (rouge quand coupés), **main** (cyan quand levée, annonce sur la vidéo ; nom lu = texte visible), **réagir** (menu : D'accord, Bravo, Plus fort svp), thermomètre « Vous suivez ? » en contrôle segmenté (Clair, À moitié, Pas du tout), **Quitter** en rouge. La progression de la présence n'est pas affichée (demande de Boris) ; seule la vérification **« Toujours là ? »** apparaît (carte encre, compte à rebours de 60 s, bouton cyan « Je suis là », focus placé dessus). Panneau de 380 px à quatre sections (Questions votées, Discussion, Participants, Supports), saisie en bas. **Sondage éclair** : carte encre en tête du panneau. **Vidéo en panne** : la scène explique que le cours et la discussion continuent, et que la présence reste comptée tant que la page est affichée et que l'étudiant répond aux « Je suis là » (SPEC F5), bouton « Recharger la vidéo ».

**Accueil enseignant** : même coquille que l'étudiant avec son propre menu (Accueil, Mes EC, Emploi du temps, Évaluations, Présences, Résultats). Bloc fort : la prochaine séance (« Prochaine séance dans 3 h 38 », TD, classe, salle, bouton cyan « QR de présence » pour les séances en salle). **Copies à valider** : réponses rédigées pré-notées par l'assistant ; la copie, la proposition de l'assistant (note et justification, carte cyan pâle), le champ « Votre note » prérempli et « Valider et suivante » : rien n'est publié sans validation. À droite : le CC en cours (copies remises, étudiants qui composent) et la journée.

**Comptes (scolarité, administrateur)** : coquille de gestion (menu réduit à Accueil, ni barre d'onglets ni boutons inactifs, déconnexion à droite). Deux cartes : « Importer des comptes » (zone de dépôt en pointillés, « Vérifier le fichier » puis « Créer les N comptes » ; anomalies listées ligne par ligne, rien n'est créé tant qu'il en reste ; la fiche des mots de passe provisoires est téléchargée une seule fois) et « Mot de passe oublié » (matricule ou e-mail, nouveau mot de passe provisoire affiché en grand, à remettre en main propre).
