# EduSmart ENSPD

Plateforme de cours en ligne pour l'École nationale supérieure polytechnique de Douala (ENSPD).
Les enseignants y font cours en direct, la présence se compte toute seule, les contrôles continus
se passent et se corrigent en ligne, et chaque étudiant suit ses résultats et son emploi du temps.

Le projet couvre toute l'école : 12 départements, 33 filières, environ 635 matières (EC). Le
pilote se fait au département Génie informatique et télécommunications (GIT).

<!-- Démo en ligne : ajouter le lien Vercel ici -->

![Accueil d'une enseignante : le cours en ligne en cours, la journée et les jours qui viennent](docs/apercu.png)

## Pourquoi ce projet

Je voulais réunir dans une seule application ce qu'il faut pour faire cours à distance dans une
école d'ingénieurs : la visio, l'appel, les contrôles et les notes. Le tout pensé pour la réalité
du terrain : des étudiants qui se connectent surtout depuis un téléphone Android d'entrée de
gamme, avec une connexion lente ou instable.

Je l'ai conçue et développée seul, du modèle de données à l'interface, en partant des vrais
documents de l'école (grilles des enseignements, règles de présence et d'évaluation).

## Ce qui fonctionne aujourd'hui

- **Comptes et rôles** : étudiant, délégué, enseignant, responsable de filière, chef de
  département, scolarité, administrateur. Chacun ne voit que son périmètre (sa classe, ses
  matières, son département).
- **Inscription des étudiants** en libre-service, validée ensuite par le responsable de filière.
- **Import de la grille des enseignements** depuis le fichier Excel de la scolarité. Les
  anomalies sont listées, rien n'est corrigé en silence, et la publication se fait en tout ou rien.
- **Emploi du temps** : planification des séances, détection des conflits (salle, enseignant,
  classe), report d'une séance.
- **Salle de cours en direct** : vidéo Jitsi, questions votées par les étudiants, discussion,
  supports de cours, « thermomètre » anonyme de compréhension.
- **Présence automatique** : un étudiant est présent s'il a suivi au moins 85 % de la séance
  (signal de présence régulier et vérifications aléatoires). Repli par QR code en salle,
  justificatifs d'absence traités par la scolarité.
- **Contrôles continus** : QCM et questions rédigées, chronométrés, correction par l'enseignant,
  publication des résultats.
- **Notifications et recherche** (`Ctrl K`) sur tout ce qui concerne le compte connecté.
- Interface en mode clair et sombre, conçue d'abord pour un écran de 360 px.

Encore à faire : résumés de cours par IA à partir de la transcription, tableaux de bord, mode
hors connexion complet (PWA).

## Stack technique

| | |
|---|---|
| Backend | Python 3.12, FastAPI, SQLModel, Alembic, SQLite (WAL) ou PostgreSQL, APScheduler |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS v4, shadcn/ui, TanStack Query, Zustand |
| Temps réel | WebSockets (présence, salle de cours), Jitsi en iframe pour la vidéo |
| Qualité | pytest, Playwright, ruff, ESLint, GitHub Actions |
| Démo | Vercel (interface), Render (API), Supabase (PostgreSQL) |

## Quelques choix techniques

**Sécurité.** Mots de passe hachés en argon2, jeton d'accès de 15 minutes, jeton de
rafraîchissement en cookie `httpOnly` avec rotation et révocation. Limitation des tentatives par
adresse IP et par compte, avec verrouillage temporaire. Chaque route vérifie le rôle *et* le
périmètre côté serveur, et chaque règle d'accès a son test, refus compris. Toute modification
d'une note, d'une présence ou d'un compte est inscrite dans un journal d'audit. CSP stricte,
fichiers déposés contrôlés par leur contenu réel et stockés hors du dossier public.

**Contrat entre backend et frontend.** Le client TypeScript est généré depuis le schéma OpenAPI
de FastAPI. La CI échoue si quelqu'un modifie l'API sans régénérer le client.

**Réseau lent.** Chaque écran est chargé à la demande et le JavaScript initial est plafonné à
250 Ko gzip, avec un script qui fait échouer la CI au-delà. Polices embarquées, aucune ressource
chargée depuis un CDN.

**Exploitation sans Docker.** Le serveur de l'école n'a pas Docker : le backend tourne en service
systemd derrière nginx. Sauvegarde quotidienne de la base, vérifiée avant d'être gardée, et
procédure de restauration testée.

**Tests.** 342 tests backend, 99 % de couverture. La CI lance aussi les migrations en montée et
en descente, les parcours Playwright, `pip-audit` et `npm audit`.

## Lancer le projet en local

Il faut Python 3.12, [uv](https://docs.astral.sh/uv/getting-started/installation/) et Node 22.
Ni Docker ni clé secrète.

```bash
./demarrer.sh
```

Puis ouvrir http://127.0.0.1:5173. Le premier lancement installe les dépendances, crée la base et
charge des données de démonstration (quelques minutes). `Ctrl+C` arrête tout. Pour repartir de
zéro, supprimer `backend/data/edusmart.db`.

### Comptes de démonstration

Le mot de passe, commun à tous les comptes, est communiqué sur demande.

| Rôle | Identifiant |
|---|---|
| Étudiante, génie logiciel 3 | `DEMO-ETU` |
| Délégué, génie logiciel 3 | `DEMO-DEL` |
| Étudiante, tronc commun 1 | `DEMO-TC1` |
| Enseignante, génie logiciel 3 | `enseignant@demo.edusmart` |
| Enseignant, tronc commun | `enseignant2@demo.edusmart` |
| Responsable de filière | `resp.filiere@demo.edusmart` |
| Chef de département | `chef.departement@demo.edusmart` |
| Scolarité | `scolarite@demo.edusmart` |
| Administrateur | `admin@demo.edusmart` |

### Pour faire le tour en dix minutes

Ouvrir deux navigateurs (ou une fenêtre privée) pour être connecté avec deux comptes.

1. Deux cours en ligne commencent deux minutes après le lancement. L'enseignant ouvre la salle
   depuis son accueil, l'étudiant la rejoint. La vidéo demande une connexion Internet.
2. Avec `DEMO-TC1`, passer le « CC1 Analyse réelle 1 », puis le corriger et publier les résultats
   avec `enseignant2@demo.edusmart`.
3. Avec `scolarite@demo.edusmart`, regarder l'import de la grille et les justificatifs.
4. Passer l'outil de développement du navigateur en mode mobile (360 px).

## Documentation

- [Spécification fonctionnelle](docs/SPEC.md) : périmètre et modèle de données
- [Design system](docs/DESIGN.md)
- [Déploiement et exploitation](docs/DEPLOIEMENT.md) : démo en ligne, serveur de production,
  sauvegardes, commandes de vérification
- [Rapports de fin d'étape](docs/preuves/) : tests, captures, revue de sécurité

## Auteur

LONTSIE YEMAGOU Boris
