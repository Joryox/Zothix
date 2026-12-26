import { describe, expect, it } from "vitest";
import { direccion, orientacionCamara } from "../sensores";

describe("sensores", () => {
  it("la_matriz_de_rotacion_da_rumbo_altura_y_giro_de_la_camara", () => {
    // Celular vertical (beta = 90°) con la cámara de atrás hacia el norte.
    expect(orientacionCamara(0, 90, 0)).toEqual({ rumbo: 0, altura: 0, giro: 0 });
    // Girado 90° a la izquierda (alfa crece hacia el oeste): la cámara mira al oeste.
    expect(orientacionCamara(90, 90, 0)).toEqual({ rumbo: 270, altura: 0, giro: 0 });
    expect(orientacionCamara(270, 90, 0).rumbo).toBe(90);
    // Inclinado hacia atrás (beta = 135°): la cámara sube 45° sobre el horizonte.
    expect(orientacionCamara(0, 135, 0)).toEqual({ rumbo: 0, altura: 45, giro: 0 });
    // Acostado boca arriba: la cámara de atrás mira al suelo.
    expect(orientacionCamara(0, 0, 0).altura).toBe(-90);
  });

  it("con_la_pantalla_horizontal_la_foto_no_queda_ladeada", () => {
    // Celular acostado de lado (horizontal), derecho, mirando al norte: la pantalla dice 90°.
    expect(orientacionCamara(90, 0, -90, 90)).toEqual({ rumbo: 0, altura: 0, giro: 0 });
    // La misma postura sin avisar que la pantalla giró: la foto saldría girada 90°.
    expect(orientacionCamara(90, 0, -90, 0).giro).toBe(90);
  });

  it("nombra_la_direccion", () => {
    expect(direccion(312)).toBe("noroeste");
    expect(direccion(180)).toBe("sur");
    expect(direccion(-30)).toBe("noroeste");
    expect(direccion(359)).toBe("norte");
  });
});
