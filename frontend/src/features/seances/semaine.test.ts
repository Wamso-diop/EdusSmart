import { describe, expect, it } from "vitest";
import { ajouter, debutDu, etatSeance, heure, jourDe, lundi, nomDuJour } from "./semaine";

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

describe("etatSeance", () => {
  const t = (iso: string) => Date.parse(iso);
  const [d, f] = ["2026-12-15T08:00:00+01:00", "2026-12-15T10:00:00+01:00"];
  it("compte à rebours, en cours, terminée", () => {
    expect(etatSeance(d, f, t("2026-12-15T07:48:30+01:00"))).toBe("Commence dans 12 min");
    expect(etatSeance(d, f, t("2026-12-15T05:45:00+01:00"))).toBe("Commence dans 2 h 15");
    expect(etatSeance(d, f, t("2026-12-15T08:00:00+01:00"))).toBe("En cours, fin à 10 h 00");
    expect(etatSeance(d, f, t("2026-12-15T10:00:00+01:00"))).toBe("Terminée");
  });
  it("demain et les jours suivants, en heure de Douala", () => {
    expect(etatSeance(d, f, t("2026-12-15T00:30:00+01:00"))).toBe("Commence dans 7 h 30");
    expect(etatSeance(d, f, t("2026-12-14T23:30:00+01:00"))).toBe("Demain à 08 h 00");
    expect(etatSeance(d, f, t("2026-12-13T20:00:00+01:00"))).toBe("Mardi 15 décembre à 08 h 00");
  });
});
