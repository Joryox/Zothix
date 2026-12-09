import { describe, expect, it } from "vitest";
import { direccion, rumboCamara } from "../sensores";

describe("sensores", () => {
  it("la_matriz_de_rotacion_da_rumbo_y_altura_de_la_camara", () => {
    // Celular vertical (beta = 90°) con la cámara de atrás hacia el norte.
    expect(rumboCamara(0, 90, 0)).toEqual({ rumbo: 0, altura: 0 });
    // Girado 90° a la izquierda (alfa crece hacia el oeste): la cámara mira al oeste.
    expect(rumboCamara(90, 90, 0)).toEqual({ rumbo: 270, altura: 0 });
    expect(rumboCamara(270, 90, 0).rumbo).toBe(90);
    // Inclinado hacia atrás (beta = 135°): la cámara sube 45° sobre el horizonte.
    expect(rumboCamara(0, 135, 0)).toEqual({ rumbo: 0, altura: 45 });
    // Acostado boca arriba: la cámara de atrás mira al suelo.
    expect(rumboCamara(0, 0, 0).altura).toBe(-90);
    expect(direccion(312)).toBe("noroeste");
    expect(direccion(180)).toBe("sur");
  });
});
