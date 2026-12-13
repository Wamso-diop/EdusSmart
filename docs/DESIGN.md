# Brief de design EduSmart

Ce document s'adresse au skill de design (frontend-design) de Claude Code. Il fixe les exigences ; les choix esthétiques (palette complète, typographie, mise en page, mouvement) sont à proposer par le skill puis à valider par le porteur du projet, Boris.

Les premières pistes proposées (bleu-violet générique, « cahier corrigé », « Ndop », « tableau noir », « Indigo et tricolore », IBM Plex Sans, Libre Franklin, Noto Sans, Unbounded, Atkinson Hyperlegible) ont été **refusées**. Ne pas les reproposer.

## 1. Le produit

EduSmart est la plateforme de cours en ligne de l'École Nationale Supérieure Polytechnique de Douala (ENSPD, Université de Douala, Cameroun) : cours en direct, présence automatique (règle des 80 %), contrôles continus en ligne, résultats, résumés de cours par l'assistant IA. Elle sert toute l'école : 12 départements, 33 filières.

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

- Les **surtitres** : petites lignes au-dessus d'un titre (« Résultat publié », « Lundi 15 décembre », « Prochain cours »…). Une information de contexte va dans la phrase ou sous le titre, jamais au-dessus.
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
6. Accueil enseignant (séances du jour, présences à trancher, copies à valider).

Contenu réel à utiliser : codes et intitulés d'EC de l'ENSPD (ex. EPD-GIT-3071 Modélisation UML, EPD-GIT-3031 Programmation SQL), noms d'enseignants plausibles, heures de Douala. Jamais de « Lorem ipsum ».

## 5. Méthode de travail imposée

1. **Proposer trois directions vraiment différentes** pour l'écran d'accueil étudiant mobile, chacune avec : 4 à 6 couleurs nommées (hex), une police (ou deux nettement distinctes) et la raison du choix, un schéma ASCII de la mise en page, l'élément mémorable unique de la direction.
2. Relire chaque direction contre la section 2. Si une direction ressemble à ce qu'on ferait pour n'importe quel site, la remplacer et dire pourquoi.
3. Construire les trois versions de l'accueil, faire des captures Playwright à 360 px (clair et sombre), les **montrer à Boris** et attendre son choix. Ne rien construire d'autre avant.
4. Une fois la direction choisie : écrire la section « Système retenu » en bas de ce fichier (tokens de couleur, polices, échelle typographique, espacements, rayons, mouvement, composants), puis concevoir les autres écrans.
5. Après chaque écran : captures à 360 px et 1280 px, clair et sombre ; comparer à la section 2 ; corriger ; retirer un ornement de trop ; montrer à Boris.

## Système retenu

À remplir par le skill après le choix de Boris.
