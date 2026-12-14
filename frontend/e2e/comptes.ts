// Comptes créés par backend/scripts/seed.py au démarrage de la pile de test (playwright.config.ts).
export const MDP_DEMO = "pluie-de-mangues-a-bonamoussadi";

export const COMPTES = [
  { role: "etudiant", identifiant: "DEMO-ETU", titre: "Bonjour, Aïcha" },
  { role: "delegue", identifiant: "DEMO-DEL", titre: "Bonjour, Brice" },
  { role: "enseignant", identifiant: "enseignant@demo.edusmart", titre: "Bonjour, Clarisse Ngo Nlend" },
  { role: "resp_filiere", identifiant: "resp.filiere@demo.edusmart", titre: "Bonjour, Paul" },
  { role: "chef_departement", identifiant: "chef.departement@demo.edusmart", titre: "Bonjour, Joseph" },
  { role: "scolarite", identifiant: "scolarite@demo.edusmart", titre: "Comptes" },
  { role: "admin", identifiant: "admin@demo.edusmart", titre: "Comptes" },
] as const;
