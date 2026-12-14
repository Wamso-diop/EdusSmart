# Preuve — Étape 1 : design system

Date : 14 décembre 2026. Rapport rédigé pour le porteur du projet (Boris) et pour les relecteurs des étapes suivantes.

**Statut : terminé.** Boris a validé les six écrans le 14 décembre 2026 (« c'est bon, continue »), après les avoir consultés sur le serveur de développement, et a accepté de garder la ligne de statut au-dessus du titre du bloc fort (exception ajoutée à DESIGN.md §2).

## Périmètre livré

- **Système de design** décrit dans `docs/DESIGN.md`, section « Système retenu ». Il couvre :
  - les couleurs du logo et une nuance ajoutée, `--cyan-profond` ;
  - les tokens des modes clair et sombre ;
  - la typographie Mozilla Headline et Mozilla Text ;
  - les formes et les icônes Phosphor ;
  - la coquille et les composants ;
  - le mouvement.
- **Tokens** dans `frontend/src/styles/tokens.css`, seule source de couleur. La base partagée (drapeau, logo, focus, `sr-only`, mouvement réduit) est dans `frontend/src/styles/base.css`.
- **Six écrans de DESIGN.md §4**, sous forme de maquettes React dans `frontend/src/prototypes/`. On les ouvre avec `?maquette=…` (raccourci signalé `shortcut:` dans `App.tsx`) :

  | Écran | URL | État de validation |
  |---|---|---|
  | Accueil étudiant | `?maquette=accueil` | Validé par Boris |
  | Connexion et activation par matricule | `?maquette=connexion` | À valider |
  | Passage d'un CC | `?maquette=cc` | À valider |
  | Résultat d'un CC | `?maquette=resultat` | À valider |
  | Salle de cours en direct | `?maquette=salle` | À valider |
  | Accueil enseignant | `?maquette=enseignant` | À valider |

  Boris a vu chaque écran et a répondu « continue » ; il ne l'a pas validé explicitement.
- **Référentiel** : la grille officielle est dans `docs/referentiel/grilles-enseignements-enspd.pdf`, fournie par Boris.
  - Les maquettes utilisent ses codes et intitulés réels (Génie logiciel, niveau III, semestre 5) : EPD-GIT-3011 « Réseaux LAN » et EPD-GIT-3031 « Programmation pour bases de données (langage SQL) ».
  - Les anomalies relevées dans la grille sont listées dans `docs/referentiel/anomalies-grille.md`, pour l'étape 3.

## 1. Commandes lancées et résultats

| Commande | Résultat |
|---|---|
| `npx tsc -b --noEmit` | aucune erreur |
| `npx eslint src e2e` | aucune erreur |
| `npx vitest run` | 1 fichier, 1 test, passé |
| `npm run build` | passe ; bundle initial `index` **72,7 Ko gzip** (budget 250 Ko) ; chaque maquette est chargée à la demande (la plus lourde, `Salle`, fait 15,3 Ko gzip) |
| `npm audit --audit-level=high` | 0 vulnérabilité haute ou critique (4 modérées, dans les outils de développement) |
| `uv run pytest -q` (backend, inchangé) | 35 passés |
| `uv run ruff check .` | aucune erreur |
| `validate_palette.js "#7d9195,#16707e" --mode light` (skill dataviz) | séparation daltoniens ΔE 12,2 PASS ; vision normale ΔE 15,1 PASS ; contraste ≥ 3:1 PASS ; « chroma floor » FAIL attendu (le gris de contexte est volontaire, ce contrôle vise les palettes catégorielles) |

## 2. Tests Playwright (`npx playwright test`)

**106 passés sur 106**, sur la pile complète : FastAPI + build de production + en-têtes de sécurité.

- `e2e/smoke.spec.ts` contient les 10 tests de l'étape 0.
- `e2e/maquettes.spec.ts` (nouveau) passe **23 états d'écran** à 360 et 1280 px, en clair et en sombre (92 cas). Pour chacun, il vérifie :
  - le titre visible ;
  - aucune erreur console ni violation de la CSP ;
  - aucun défilement horizontal ;
  - **audit axe-core WCAG 2.0 et 2.1, niveaux A et AA : 0 violation**.
- Deux tests de comportement complètent le fichier :
  - les touches A à D ne répondent que depuis les réponses, jamais derrière une fenêtre ouverte ;
  - Échap ferme le menu des réactions.
- Les captures sont dans `docs/preuves/captures/etape-1/` : `<écran>-<360|1280|1856>-<light|dark>.png`.
  - Le spec produit celles à 360 et 1280 px.
  - Celles à 1856 px (grand écran) viennent du script de capture de session : 12 écrans, aucun débordement.
- Limite : sur 3 exécutions complètes, une a montré une erreur console isolée (`salle-reactions`, sombre, 360 px). Elle ne s'est pas reproduite en 12 relances ciblées ni lors des deux exécutions complètes suivantes. Cause non établie ; c'est un test instable à surveiller.

## 3. Accessibilité et mouvement

- **Contrastes** : tous les textes dépassent 5:1, en clair comme en sombre (calcul du relecteur).
  - Bords des champs : nouveau token `--trait-champ`, à 3,3:1 en clair et 3,4:1 en sombre.
  - Barres de contexte de l'histogramme : `--graphe-neutre` passe de #8A9EA2 (2,8:1) à #7D9195 (3,3:1).
- **Cibles tactiles** : 44 px minimum. Les liens texte et le thermomètre de la salle, qui faisaient 32 et 40 px, sont corrigés.
- **Clavier** :
  - boîtes de dialogue natives (focus piégé, Échap) ;
  - onglets de connexion avec les flèches ;
  - raccourcis A à D limités au groupe de réponses (WCAG 2.1.4) ;
  - focus visible partout (`:focus-visible`, 3 px).
- **Noms accessibles** = texte visible pour les onglets du téléphone et les commandes de la salle (WCAG 2.5.3).
- **Mouvement** :
  - seuls `transform` et `opacity` sont animés, avec les durées des tokens ;
  - tout est coupé sous `prefers-reduced-motion` ;
  - le saut horizontal des deux éléments centrés de la salle est corrigé.

## 4. Revue de sécurité

Pas de `/security-review` à cette étape : elle ne touche ni l'authentification, ni les permissions, ni les fichiers, ni l'IA (CLAUDE.md, « Skills et outils »). Points vérifiés quand même :
- aucune ressource externe : polices servies localement par @fontsource, aucun appel réseau dans les maquettes ;
- la CSP stricte de l'étape 0 n'est violée par aucune maquette (contrôlé par le spec) ;
- aucun secret côté frontend.

## 5. Relecture par un sous-agent (`code-reviewer`, n'a pas écrit le code)

**Avis rendu :** « Pas prêt à clore ». Le sous-agent juge le design system solide (tokens seule source de couleur, mode sombre complet, bundle très léger, « l'IA propose, l'humain valide » visible dans l'interface). Il a relevé ce qui suit.

**Corrigé après la relecture :**
- Bloquants :
  - le rapport de preuve manquait (c'est ce document) ;
  - aucun spec Playwright ne couvrait les maquettes (ajouté) ;
  - **la salle annonçait une règle de présence fausse** (« comptée tant que la page reste ouverte ») ; le texte suit maintenant SPEC F5 : page affichée et réponse aux « Je suis là ».
- Importants :
  - raccourcis A à D actifs derrière une fenêtre ;
  - noms accessibles des onglets ;
  - cibles de 32 et 40 px ;
  - bords de champs à 1,26:1 ;
  - `role="menu"` et `role="toolbar"` déclarés sans leur comportement (remplacés par `group`, avec Échap) ;
  - `aria-label` posés sur des éléments sans rôle ;
  - statut « En direct » en pastille et formes en pilule (interdits de §2) ;
  - police à chasse fixe dans le sondage ;
  - durée écrite en dur ;
  - saut des animations centrées ;
  - styles du drapeau et du logo rangés dans `prototypes/` ;
  - `lucide-react` inutilisé (retiré ; `components.json` est passé à Phosphor).
- Mineurs : compteur de réponses du CC calculé au lieu de +1 en dur ; nom écrit en dur dans la salle.

**Non corrigé, avec la raison :**
- **Surtitres** : la ligne de statut cyan au-dessus du titre du bloc fort (« Salle ouverte, début dans 8 min ») pose problème. DESIGN.md la prescrit dans « Système retenu » mais l'interdit en §2. Décision à prendre par Boris (§ 6).
- **Validation de cinq écrans** : seul Boris peut les valider.
- **Durée `--duree` de 200 ms pour les entrées** (CC, salle) : elle est documentée dans les tokens ; DESIGN.md parle de 120 ms. À aligner avec la décision sur le mouvement.
- Jauge cyan sur cyan pâle (2,0:1) et point de notification (2,3:1) : la valeur est toujours écrite en texte à côté, donc l'information ne repose pas sur la couleur seule. Toléré pour les maquettes, à reprendre dans les composants réels.
- `vaul` est installé mais pas utilisé. Il est gardé pour les feuilles glissantes mobiles prévues dans la pile de CLAUDE.md ; la maquette utilise un `<dialog>` natif.
- `::backdrop` avec variables CSS : les Chrome antérieurs à la version 122 affichent un fond transparent. Sans gravité.
- La classe « GIT 3 » est un nom inventé : EPD-GIT-3031 est mutualisé entre GL, MSI et SSI. Le nom réel des classes est à fournir par la scolarité (étape 3).

## 5 bis. Décision de Boris après la relecture (14 décembre 2026)

« Conservons 85 % pour valider la présence ; besoin de la validation de l'enseignant : c'est fastidieux. » Conséquences :
- **SPEC F5** : présent dès 85 % ; le statut « partiel » et l'arbitrage par l'enseignant sont supprimés ; tout est automatique.
- **PLAN étape 5** : l'écran d'arbitrage est retiré. Nouveau critère : 102 minutes sur 120 donnent « présent », 100 minutes donnent « absent ».
- CLAUDE.md et DESIGN.md sont mis à jour (« règle des 85 % »).
- **Maquettes** :
  - la carte « Présences à trancher » disparaît de l'accueil enseignant ;
  - l'accueil étudiant affiche « Dès 85 % suivis ».
- **Correction annexe** : la carte « Présence » de l'accueil étudiant affichait « minimum exigé 80 % » pour le mois. Cette règle mensuelle n'existe pas dans la SPEC (confusion avec le seuil par séance) : la mention et le repère sur la jauge sont retirés. Si l'école fixe un minimum mensuel, il faudra le fournir.
- Tests de l'accueil et de l'accueil enseignant relancés : 8 sur 8, audit axe sans violation.

## 6. Ce qui reste à faire et limites connues

**Décisions attendues de Boris :**
1. Valider (ou corriger) les cinq écrans marqués « à valider ».
2. Trancher la contradiction sur la ligne de statut au-dessus du titre du bloc fort (« Salle ouverte, début dans 8 min », « Prochaine séance dans 3 h 38 ») : on la garde comme statut, ou on la passe sous le titre.

**Questions ouvertes (non inventées, à fournir par l'école) :**
- activation par matricule et code par e-mail ;
- procédure de mot de passe oublié ;
- règles de mot de passe ;
- drapeau sur les autres pages (exception actuelle : la page de connexion) ;
- anonymat du thermomètre et des questions ;
- affichage de la correction après un CC ;
- seuil d'alerte en fin de minuteur ;
- masquage de la barre d'outils Jitsi/JaaS ;
- logo : décision sur `Logo.png` et version SVG originale.

**Limites :**
- Les écrans sont des **maquettes** (`src/prototypes/`, données de démonstration fictives sauf les codes d'EC). Les vrais composants (`components/ui/`, `components/`) seront construits avec chaque fonctionnalité, à partir de ces maquettes, à partir de l'étape 2. Le raccourci `?maquette=` disparaîtra à ce moment-là.
- Pas de test au lecteur d'écran réel (seulement axe et le clavier).
- Pas de test sur un vrai téléphone Android ni en « Slow 3G ».
- La CI GitHub n'a pas encore tourné (dépôt sans remote).

## Verdict

Les contrôles automatiques sont verts : types, lint, tests unitaires, build, audit des dépendances, 106 tests Playwright dont 92 audits axe sans violation. Les points bloquants et importants de la relecture qui relèvent du code sont corrigés.

Les six écrans sont validés par Boris et la question de la ligne de statut est tranchée : **l'étape 1 est terminée.** Les questions ouvertes du § 6 restent à fournir par l'école ; elles concernent les étapes suivantes.
