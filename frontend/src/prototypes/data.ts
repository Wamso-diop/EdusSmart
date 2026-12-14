// Données de démonstration pour les maquettes de l'étape 1 (heure de Douala).
// Codes et intitulés d'EC tirés de docs/referentiel/grilles-enseignements-enspd.pdf
// (filière Génie logiciel, niveau III, semestre 5). Noms, notes et horaires sont fictifs.
const SQL = "Programmation pour bases de données (langage SQL)";
export const etudiant = { prenom: "Aïcha", initiales: "AN" };

export const maintenant = "10:22";
export const minutesAvantCours = 8;

export type Seance = {
  debut: string;
  fin: string;
  code: string;
  intitule: string;
  type: "CM" | "TD" | "TP";
  enseignant: string;
  mode: "en ligne" | "en salle";
  etat: "terminee" | "a-venir" | "plus-tard";
  presence?: string;
};

export const journee: Seance[] = [
  {
    debut: "08:00",
    fin: "10:00",
    code: "EPD-GIT-3031",
    intitule: SQL,
    type: "CM",
    enseignant: "Dr Ngo Nlend",
    mode: "en ligne",
    etat: "terminee",
    presence: "Présente, 96 % du cours suivi",
  },
  {
    debut: "10:30",
    fin: "12:30",
    code: "EPD-GIT-3011",
    intitule: "Réseaux LAN",
    type: "CM",
    enseignant: "M. Tchakounté",
    mode: "en ligne",
    etat: "a-venir",
  },
  {
    debut: "14:00",
    fin: "16:00",
    code: "EPD-GIT-3031",
    intitule: SQL,
    type: "TD",
    enseignant: "Dr Ngo Nlend",
    mode: "en salle",
    etat: "plus-tard",
  },
];

export const cc = {
  intitule: `CC de ${SQL}`,
  code: "EPD-GIT-3031",
  fermeture: "18:00",
  questions: 20,
  duree: 45,
};

export const presenceMois = { mois: "décembre", taux: 92, suivies: 23, total: 25, seuil: 80 };

/** Minutes depuis 7:00 : position sur une échelle de la journée 7:00 → 19:00. */
export const minutesDepuis7h = (h: string) => {
  const [hh, mm] = h.split(":").map(Number);
  return (hh - 7) * 60 + mm;
};
export const DUREE_JOURNEE = 12 * 60;

export const profil = { nom: "Aïcha Ndjock", parcours: "Génie logiciel, niveau III" };

export const derniereNote = {
  evaluation: `CC 1 de ${SQL}`,
  note: "14,5",
  moyenneClasse: "11,2",
  publieeLe: "vendredi",
};

/** Passage du CC : contenu de démonstration (questions de SQL rédigées pour la maquette). */
export const passage = {
  intitule: `CC de ${SQL}`,
  code: "EPD-GIT-3031",
  total: 20,
  courante: 7,
  restant: "31:42",
  repondues: [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14, 16, 17],
  marquees: [4, 11],
};

export type QuestionCc =
  | { type: "unique" | "multiple"; enonce: string; code?: string; choix: string[] }
  | { type: "redigee"; enonce: string };

export const questionsCc: Record<"unique" | "multiple" | "redigee", QuestionCc> = {
  unique: {
    type: "unique",
    enonce: "Quelle clause filtre les groupes produits par GROUP BY ?",
    code: "SELECT filiere, COUNT(*)\nFROM etudiant\nGROUP BY filiere\n______ COUNT(*) > 30;",
    choix: ["WHERE", "HAVING", "ORDER BY", "LIMIT"],
  },
  multiple: {
    type: "multiple",
    enonce: "Parmi ces contraintes, lesquelles garantissent que deux lignes n'ont pas la même valeur dans une colonne ?",
    choix: ["PRIMARY KEY", "UNIQUE", "FOREIGN KEY", "CHECK"],
  },
  redigee: {
    type: "redigee",
    enonce:
      "Expliquez la différence entre une jointure interne (INNER JOIN) et une jointure externe gauche (LEFT JOIN). Illustrez avec un exemple sur les tables etudiant et inscription.",
  },
};

/** Résultat du CC 1 : données de démonstration (classe de 58, moyenne 11,2). */
export const resultat = {
  evaluation: `CC 1 de ${SQL}`,
  code: "EPD-GIT-3031",
  note: 14.5,
  publieLe: "vendredi 11 décembre",
  validePar: "Dr Ngo Nlend",
  rang: 9,
  effectif: 58,
  moyenne: 11.2,
  meilleure: 18.5,
  // Répartition par tranches de 2 points : [0–2), [2–4) … [18–20]. Somme 58, moyenne 11,2.
  repartition: [0, 1, 3, 6, 11, 14, 11, 7, 4, 1],
  chapitres: [
    { nom: "Requêtes de base", obtenu: 6, max: 6 },
    { nom: "Agrégats et GROUP BY", obtenu: 4, max: 5 },
    { nom: "Jointures", obtenu: 2.5, max: 5 },
    { nom: "Sous-requêtes", obtenu: 2, max: 4 },
  ],
  aRevoir: [
    { numero: 12, sujet: "LEFT JOIN et lignes sans correspondance", obtenu: 0, max: 1.5 },
    { numero: 15, sujet: "Sous-requête corrélée avec EXISTS", obtenu: 0, max: 2 },
    { numero: 18, sujet: "Jointure de trois tables", obtenu: 1, max: 2 },
  ],
  conseil:
    "Vos requêtes simples et vos agrégats sont solides. Les points perdus viennent surtout des jointures externes et des sous-requêtes : reprenez la partie du support consacrée aux jointures, puis réécrivez les questions 12 et 18 avec LEFT JOIN en notant à chaque fois quelles lignes disparaissent avec INNER JOIN.",
};

/** Salle de cours en direct (Réseaux LAN, 10:30 à 12:30) : état à 11:12. */
export const salle = {
  intitule: "Réseaux LAN",
  type: "Cours magistral",
  enseignant: "M. Tchakounté",
  code: "EPD-GIT-3011",
  debutReel: "10:31",
  maintenant: "11:12",
  dureeMin: 120,
  suiviesMin: 41,
  seuil: 80,
  participants: 52,
  questions: [
    { id: 1, texte: "Pourquoi un switch réduit-il les collisions par rapport à un hub ?", auteur: "Brice", votes: 14, votee: true, repondue: false },
    { id: 2, texte: "Peut-on faire communiquer deux VLAN sans routeur ?", auteur: "Junior", votes: 9, votee: false, repondue: false },
    { id: 3, texte: "CSMA/CD sert-il encore sur un réseau entièrement commuté ?", auteur: "Aïcha", votes: 6, votee: false, repondue: true },
  ],
  discussion: [
    { auteur: "M. Tchakounté", texte: "Le support du chapitre 3 est dans l'onglet Supports.", heure: "10:34", enseignant: true },
    { auteur: "Brice", texte: "Merci monsieur, on voit bien l'écran.", heure: "10:35" },
    { auteur: "Linda", texte: "Le son coupe un peu de mon côté.", heure: "10:52" },
  ],
  supports: [
    { nom: "Chapitre 3, commutation et VLAN", format: "PDF", taille: "1,2 Mo" },
    { nom: "Exercices du TD 3", format: "PDF", taille: "340 Ko" },
  ],
  sondage: {
    question: "Quelle norme définit le marquage des trames VLAN ?",
    choix: ["802.3", "802.1Q", "802.11", "802.1X"],
    resteSec: 74,
  },
};

/** Accueil enseignant : Dr Ngo Nlend, EPD-GIT-3031, lundi 14 décembre à 10:22. */
export const enseignant = { nom: "Dr Ngo Nlend", initiales: "NN", parcours: "Département GIT" };

export const journeeEnseignant = [
  { debut: "08:00", fin: "10:00", intitule: SQL, type: "CM", classe: "GIT 3", mode: "en ligne", etat: "terminee" },
  { debut: "14:00", fin: "16:00", intitule: SQL, type: "TD", classe: "GIT 3", mode: "en salle", etat: "a-venir" },
] as const;

export const prochaineEnseignant = { ...journeeEnseignant[1], salle: "Salle B12", inscrits: 58, dans: "3 h 38" };

/** Présences partielles (50 à 79 %) du CM de 08:00, à trancher par l'enseignant (SPEC F5). */
export const aTrancher = [
  { nom: "Brice Mbarga", taux: 72, detail: "Arrivé à 08:31" },
  { nom: "Linda Etoa", taux: 64, detail: "Deux « Je suis là » manqués" },
  { nom: "Paul Nkoulou", taux: 55, detail: "Parti à 09:12" },
];

export const ccEnCours = { intitule: `CC de ${SQL}`, fermeture: "18:00", remises: 41, inscrits: 58, enCours: 6 };

/** Réponses rédigées pré-notées par l'assistant, en attente de validation (SPEC F7, CLAUDE.md règle 8). */
export const copiesAValider = {
  evaluation: `CC 1 de ${SQL}`,
  question: 18,
  sujet: "Jointure de trois tables",
  bareme: 2,
  total: 12,
  exemple: {
    copie: "Copie 1 sur 12",
    reponse:
      "SELECT e.nom, c.intitule FROM etudiant e JOIN inscription i ON i.etudiant_id = e.id JOIN cours c ON c.id = i.cours_id;",
    noteIa: 1.5,
    justification: "Les deux jointures sont correctes. Il manque le filtre sur le semestre demandé dans l'énoncé.",
  },
};
