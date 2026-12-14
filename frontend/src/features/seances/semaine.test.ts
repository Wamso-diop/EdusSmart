import { describe, expect, it } from "vitest";
import { ajouter, debutDu, heure, jourDe, lundi, nomDuJour } from "./semaine";

describe("semaine (heure de Douala)", () => {
  it("trouve le lundi, y compris depuis un dimanche et à travers un changement d'année", () => {
    expect(lundi("2026-12-15")).toBe("2026-12-14");
    expect(lundi("2026-12-14")).toBe("2026-12-14");
    expect(lundi("2026-12-20")).toBe("2026-12-14");
    expect(lundi("2027-01-01")).toBe("2026-12-28");
  });
  it("ajoute des jours au-delà du mois", () => {
    expect(ajouter("2026-12-28", 7)).toBe("2027-01-04");
    expect(ajouter("2026-03-01", -1)).toBe("2026-02-28");
  });
  it("lit le jour et l'heure à Douala, pas en UTC", () => {
    expect(jourDe(new Date("2026-12-14T23:30:00Z"))).toBe("2026-12-15");
    expect(heure("2026-12-14T07:00:00Z")).toBe("08 h 00");
    expect(debutDu("2026-12-14")).toBe("2026-12-14T00:00:00+01:00");
    expect(nomDuJour("2026-12-14")).toBe("Lundi 14 décembre");
  });
});
