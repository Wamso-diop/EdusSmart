import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { Command } from "cmdk";
import { MagnifyingGlass } from "@phosphor-icons/react";
import { api } from "@/lib/api/client";
import { heure, nomDuJour, jourDe } from "@/features/seances/semaine";

export type Page = { label: string; vers: string };
type Resultat = { groupe: string; titre: string; detail: string; lien: string };

/** Ce que chacun peut chercher, lu sur les routes qu'il a déjà le droit d'appeler : aucune
 *  donnée hors de son périmètre ne passe par la recherche. */
async function charger(roles: string[]): Promise<Resultat[]> {
  const maintenant = Date.now();
  const jour = 86_400_000;
  const du = new Date(maintenant - 7 * jour).toISOString();
  const au = new Date(maintenant + 28 * jour).toISOString();
  const etudiant = roles.some((r) => r === "etudiant" || r === "delegue");
  const [seances, ccs, ecs] = await Promise.all([
    api.GET("/seances", { params: { query: { du, au } } }).then((r) => r.data ?? []),
    etudiant ? api.GET("/evaluations/moi").then((r) => r.data ?? []) : [],
    roles.includes("enseignant") ? api.GET("/ecs/miens").then((r) => r.data ?? []) : [],
  ]);
  return [
    ...seances.map((s) => ({
      groupe: "Séances",
      titre: s.ec_intitule,
      detail: `${s.type}, ${nomDuJour(jourDe(new Date(s.debut)))} à ${heure(s.debut)}, ${s.enseignant}`,
      lien: s.statut === "en_cours" ? `/cours/${s.id}` : "/emploi-du-temps",
    })),
    ...ccs.map((c) => ({
      groupe: "Contrôles continus",
      titre: c.titre,
      detail: c.note != null ? `${c.ec_intitule}, note ${c.note} sur ${c.total}` : c.ec_intitule,
      lien: c.note != null ? `/resultats/${c.id}` : "/cc",
    })),
    ...ecs.map((e) => ({ groupe: "Mes EC", titre: e.intitule, detail: e.code, lien: "/evaluations" })),
  ];
}

const plat = (t: string) => t.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
/** Chaque mot tapé doit apparaître (sans accents ni casse) : pas de correspondance floue surprenante. */
const filtre = (valeur: string, cherche: string) => {
  const v = plat(valeur);
  return plat(cherche).split(/\s+/).every((mot) => v.includes(mot)) ? 1 : 0;
};

/** Palette de recherche (Ctrl K) : pages, séances, CC et EC de l'utilisateur. */
export function Recherche({
  ouvert,
  changer,
  pages,
  roles,
}: {
  ouvert: boolean;
  changer: (o: boolean) => void;
  pages: Page[];
  roles: string[];
}) {
  const aller = useNavigate();
  const [resultats, setResultats] = useState<Resultat[] | null>(null);
  const [hors, setHors] = useState(false);

  useEffect(() => {
    if (!ouvert) return;
    charger(roles)
      .then((r) => {
        setResultats(r);
        setHors(false);
      })
      .catch(() => setHors(true));
  }, [ouvert, roles]);

  const groupes = new Map<string, Resultat[]>();
  for (const r of [
    ...pages.map((p) => ({ groupe: "Pages", titre: p.label, detail: "", lien: p.vers })),
    ...(resultats ?? []),
  ]) {
    groupes.set(r.groupe, [...(groupes.get(r.groupe) ?? []), r]);
  }

  return (
    <Command.Dialog
      open={ouvert}
      onOpenChange={changer}
      label="Rechercher"
      filter={filtre}
      className="rch"
      overlayClassName="rch-voile"
      contentClassName="rch-boite"
    >
      <div className="rch-saisie">
        <MagnifyingGlass aria-hidden="true" />
        <Command.Input placeholder="Rechercher un cours, un CC, une page" />
        <kbd>Échap</kbd>
      </div>
      <Command.List className="rch-liste">
        <Command.Empty>
          {hors ? "Pas de connexion : seules les pages sont proposées." : "Aucun résultat."}
        </Command.Empty>
        {resultats === null && !hors && <Command.Loading>Chargement…</Command.Loading>}
        {[...groupes].map(([groupe, liste]) => (
          <Command.Group key={groupe} heading={groupe}>
            {liste.map((r, i) => (
              <Command.Item
                key={`${r.lien}-${r.titre}-${i}`}
                value={`${r.titre} ${r.detail} ${i}`}
                onSelect={() => {
                  changer(false);
                  aller(r.lien);
                }}
              >
                <span className="rch-titre">{r.titre}</span>
                {r.detail && <span className="rch-detail">{r.detail}</span>}
              </Command.Item>
            ))}
          </Command.Group>
        ))}
      </Command.List>
    </Command.Dialog>
  );
}
