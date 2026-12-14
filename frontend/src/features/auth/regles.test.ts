import { describe, expect, it } from "vitest";
import { schemaMotDePasse } from "./regles";

const essai = (actuel: string, nouveau: string, confirmation = nouveau) =>
  schemaMotDePasse.safeParse({ actuel, nouveau, confirmation });

describe("règle du mot de passe (côté navigateur)", () => {
  it("accepte 10 caractères sans règle de composition", () => {
    expect(essai("Kx7mPq2wRt", "pluie sur wouri").success).toBe(true);
  });
  it("refuse moins de 10 caractères, une confirmation différente, le même que le provisoire", () => {
    expect(essai("Kx7mPq2wRt", "court").error?.issues[0].message).toBe("Au moins 10 caractères.");
    expect(essai("Kx7mPq2wRt", "pluie sur wouri", "autre").error?.issues[0].path).toEqual(["confirmation"]);
    expect(essai("Kx7mPq2wRt", "Kx7mPq2wRt").error?.issues[0].path).toEqual(["nouveau"]);
  });
});
