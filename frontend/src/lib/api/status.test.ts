import { describe, expect, it } from "vitest";
import { statusLabel } from "./status";

describe("statusLabel", () => {
  it("explique chaque état en français", () => {
    expect(statusLabel("ok")).toBe("Serveur joignable");
    expect(statusLabel("injoignable")).toMatch(/connexion/);
    expect(statusLabel("chargement")).toMatch(/Vérification/);
  });
});
