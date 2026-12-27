import { describe, expect, it } from "vitest";
import { aAltAz, separacion } from "../cielo";
import { angulos, corregir, direccion, marcoCamara, redondearLugar, suavizar } from "../sensores";

const hacia = (alpha: number, beta: number, gamma: number, pantalla = 0) => angulos(marcoCamara(alpha, beta, gamma, pantalla));

describe("sensores", () => {
  it("la_matriz_de_rotacion_da_rumbo_altura_y_giro_de_la_camara", () => {
    // Celular vertical (beta = 90°) con la cámara de atrás hacia el norte.
    expect(hacia(0, 90, 0)).toEqual({ rumbo: 0, altura: 0, giro: 0 });
    // Girado 90° a la izquierda (alfa crece hacia el oeste): la cámara mira al oeste.
    expect(hacia(90, 90, 0)).toEqual({ rumbo: 270, altura: 0, giro: 0 });
    expect(hacia(270, 90, 0).rumbo).toBe(90);
    // Inclinado hacia atrás (beta = 135°): la cámara sube 45° sobre el horizonte.
    expect(hacia(0, 135, 0)).toEqual({ rumbo: 0, altura: 45, giro: 0 });
    // Acostado boca arriba: la cámara de atrás mira al suelo.
    expect(hacia(0, 0, 0).altura).toBe(-90);
    // Con decimales: sin ellos las etiquetas brincan de grado en grado.
    expect(hacia(277.7, 127.7, 0)).toEqual({ rumbo: 82.3, altura: 37.7, giro: 0 });
  });

  it("con_la_pantalla_horizontal_la_foto_no_queda_ladeada", () => {
    // Celular acostado de lado (horizontal), derecho, mirando al norte: la pantalla dice 90°.
    expect(hacia(90, 0, -90, 90)).toEqual({ rumbo: 0, altura: 0, giro: 0 });
    // La misma postura sin avisar que la pantalla giró: la foto saldría girada 90°.
    expect(hacia(90, 0, -90, 0).giro).toBe(90);
  });

  it("suavizar_no_brinca_al_pasar_de_359_a_0_grados", () => {
    const medio = angulos(suavizar(marcoCamara(1, 120, 0), marcoCamara(359, 120, 0), 0.5));   // rumbos 359° y 1°
    expect(Math.min(medio.rumbo, 360 - medio.rumbo)).toBeLessThan(0.01);                       // y no 180°
    expect(medio.altura).toBeCloseTo(30, 1);
    // La primera lectura, o una muy distinta, se toma tal cual.
    expect(angulos(suavizar(null, marcoCamara(90, 90, 0), 0.1)).rumbo).toBe(270);
    expect(angulos(suavizar(marcoCamara(0, 90, 0), marcoCamara(180, 90, 0), 0.1)).rumbo).toBe(180);
  });

  it("corregir_gira_y_sube_sin_ladear_el_horizonte", () => {
    const m = marcoCamara(277.7, 127.7, 0);
    expect(angulos(corregir(m, 3.95))).toEqual({ rumbo: 86.25, altura: 37.7, giro: 0 });   // de la brújula al norte verdadero
    expect(angulos(corregir(m, -90, 5))).toEqual({ rumbo: 352.3, altura: 42.7, giro: 0 });
    const ladeado = marcoCamara(20, 100, 25), antes = angulos(ladeado), luego = angulos(corregir(ladeado, 12, -4));
    expect(luego.rumbo).toBeCloseTo((antes.rumbo + 12) % 360, 1);
    expect(luego.altura).toBeCloseTo(antes.altura - 4, 1);
    expect(luego.giro).toBeCloseTo(antes.giro, 1);
    expect(separacion(corregir(m, 0).adelante, m.adelante)).toBeLessThan(0.001);
    expect(aAltAz(m.adelante).alt).toBeCloseTo(37.7, 1);
  });

  it("nombra_la_direccion_y_redondea_el_lugar", () => {
    expect(direccion(312)).toBe("noroeste");
    expect(direccion(180)).toBe("sur");
    expect(direccion(-30)).toBe("noroeste");
    expect(direccion(359)).toBe("norte");
    expect([19.3567, -99.3512].map(redondearLugar)).toEqual([19.4, -99.4]);
  });
});
