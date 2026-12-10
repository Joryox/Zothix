import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import TuCielo from "../pages/TuCielo";

afterEach(() => vi.restoreAllMocks());

const LUGARES = [{ id: "tesh", nombre: "TESH (Huixquilucan)", estado: "Estado de México", lat: 19.36, lon: -99.35, elev: 2700, zona: "America/Mexico_City" }];
const RESULTADO = {
  resumen: "Noche astronómica, 40 estrellas detectadas, cielo rural. Sobre ti: Orión, Tauro.", notas: [], aviso_objetos: null,
  limites: ["No identifica cada estrella de la foto."], guardada: null,
  metadatos: { fecha: "2026-12-07T23:00:00-06:00", lat: 19.36, lon: -99.35, alt_m: 2700, rumbo: null, altura: null, focal_35mm: 26, camara: null, origen: "formulario", campo_deg: 69.4 },
  cielo: { fase: "noche astronómica", fase_clave: "noche", momento_local: "2026-12-07T23:00:00-06:00",
    sol: { alt: -69, az: 257, direccion: "oeste" }, luna: { alt: -77, az: 235, iluminacion: 0.01, direccion: "suroeste", sobre_horizonte: false, constelacion: "Sagitario", en_tu_direccion: null },
    planetas: [{ nombre: "Saturno", constelacion: "Ballena", alt: 68, az: 145, direccion: "sureste", sobre_horizonte: true, se_ve: true, como_verlo: "a simple vista", en_tu_direccion: null, magnitud: 0.8, distancia_ua: 9.04, distancia_luz_min: 75.2, diametro_arcseg: 18.4, iluminacion: 1, ra_h: 0.2, dec_deg: -2.5, elongacion_sol: 108.9, inclinacion_anillos: -6.1, sale: "13:48", culmina: "19:52", culmina_alt: 71.4, se_oculta: "01:54 (mañana)" },
      { nombre: "Venus", constelacion: "Virgo", alt: -53, az: 278, direccion: "oeste", sobre_horizonte: false, se_ve: false, como_verlo: "a simple vista", en_tu_direccion: null, magnitud: 0.8, distancia_ua: 9.04, distancia_luz_min: 75.2, diametro_arcseg: 18.4, iluminacion: 1, ra_h: 0.2, dec_deg: -2.5, elongacion_sol: 108.9, inclinacion_anillos: null, sale: "03:43 (mañana)", culmina: "19:52", culmina_alt: 71.4, se_oculta: "01:54 (mañana)" }],
    en_tu_foto: null,
    rumbo: null, campo_deg: null, constelaciones_en_tu_direccion: [], aviso_constelaciones: null,
    constelaciones: [{ nombre: "Orión", abrev: "Ori", destacada: true, alt: 50, az: 120, direccion: "sureste", en_tu_direccion: null }],
    objetos: [{ nombre: "M42", tipo: "nebulosa", alt: 50, az: 140, direccion: "sureste", en_tu_direccion: null }],
    objetos_resumen: { sobre_horizonte: 1, total: 2, por_tipo: { nebulosa: 1 } } },
  foto: { n_estrellas: 40, brillo_fondo: 0.07, aspecto: "cielo oscuro", razones: [], imagen_marcada: "data:image/png;base64,AA==",
    ruido_sigma: 0.005, umbral: 0.027, manchas: 40, rechazadas: { grandes: 0, alargadas: 0, varios_picos: 0 },
    tamano_original: [1600, 1200], tamano_analisis: [1024, 768], color: { azul: 0.36, rojo_entre_azul: 0.84 } },
  oscuridad: { aplica: true, indice: 0.74, categoria: "rural", mensaje: "Índice 0.74 de 1: cielo rural.", coincide: true, nota: null,
    aspecto: "cielo oscuro", reglas: [{ regla: "Si hay algunas estrellas y el fondo es oscuro → rural", conclusion: "rural", fuerza: 0.8 }],
    pertenencias: { estrellas: { pocas: 0, algunas: 0.8, muchas: 0.2 }, brillo: { oscuro: 1, medio: 0, claro: 0 } } },
};

describe("mira tu cielo", () => {
  it("pide_fecha_y_lugar_cuando_la_foto_no_los_trae", async () => {
    let envios = 0;
    const fetchFalso = vi.fn(async (url: string, init?: RequestInit) => {
      if (url.includes("/tu-cielo/lugares")) return { ok: true, json: async () => LUGARES };
      if (url.includes("/tu-cielo/observaciones")) return { ok: true, json: async () => ({ total: 0, por_categoria: {} }) };
      expect((init?.headers as Record<string, string>)["X-SothiX"]).toBe("1");
      envios += 1;
      if (envios === 1) return { ok: false, status: 422, json: async () => ({ detail: "La foto no trae la fecha y la hora ni el lugar.", faltan: ["fecha", "lugar"] }) };
      const datos = init?.body as FormData;
      expect(datos.get("lugar")).toBe("tesh");
      expect(datos.get("guardar")).toBe("false");
      return { ok: true, json: async () => RESULTADO };
    });
    vi.stubGlobal("fetch", fetchFalso);
    const { container } = render(<MemoryRouter><TuCielo /></MemoryRouter>);
    const entrada = container.querySelector("input[type=file]") as HTMLInputElement;
    fireEvent.change(entrada, { target: { files: [new File(["x"], "cielo.jpg", { type: "image/jpeg" })] } });
    fireEvent.click(screen.getByText("Analizar mi cielo"));
    await waitFor(() => expect(screen.getByLabelText(/Fecha y hora/)).toBeTruthy());
    fireEvent.change(screen.getByLabelText(/Fecha y hora/), { target: { value: "2026-12-07T23:00" } });
    await waitFor(() => expect(screen.getByText("TESH (Huixquilucan) · Estado de México")).toBeTruthy());
    fireEvent.change(screen.getByLabelText(/Lugar más cercano/), { target: { value: "tesh" } });
    fireEvent.click(screen.getByText("Analizar mi cielo"));
    await waitFor(() => expect(screen.getByText(RESULTADO.resumen)).toBeTruthy());
    expect(screen.getByText("Tu cielo")).toBeTruthy();
    expect(screen.getByText(/están ahí aunque tu cámara no los vea/)).toBeTruthy();
    // Los planetas sobre el horizonte con su constelación; los que están abajo, en una sola línea.
    expect(screen.getByText("Saturno")).toBeTruthy();
    expect(screen.getByText(/68° sureste · brillo 0.8 · a simple vista/)).toBeTruthy();
    expect(screen.getByText(/bajo el horizonte, sale 03:43 \(mañana\)/)).toBeTruthy();
    // Los datos de Saturno, como en Stellarium: horario, brillo, distancia, tamaño y anillos.
    expect(screen.getByText(/sale 13:48 · culmina 19:52 \(71°\) · se oculta 01:54 \(mañana\)/)).toBeTruthy();
    expect(screen.getAllByText(/magnitud 0.8 \(a simple vista\)/).length).toBe(2);  // uno por planeta
    expect(screen.getAllByText(/9.04 UA · 1 h 15 min luz/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/18.4″ de diámetro/).length).toBeGreaterThan(0);
    expect(screen.getByText(/vistos a 6.1° \(por el sur\)/)).toBeTruthy();
  });

  it("muestra_lo_que_cae_en_la_foto_con_planetas_y_luna", async () => {
    const conFoto = { ...RESULTADO,
      metadatos: { ...RESULTADO.metadatos, rumbo: 165, altura: 60, rumbo_origen: "celular" },
      cielo: { ...RESULTADO.cielo, rumbo: 165, campo_deg: 69.4,
        luna: { ...RESULTADO.cielo.luna, sobre_horizonte: true, alt: 34, direccion: "sureste", en_tu_direccion: true },
        planetas: [{ ...RESULTADO.cielo.planetas[0], en_tu_direccion: true }],
        en_tu_foto: { constelaciones: ["Ballena", "Piscis", "Acuario"], planetas: ["Saturno"], luna: true, sol: false, objetos: ["M42"], n_objetos: 12 } } };
    vi.stubGlobal("fetch", vi.fn(async (url: string) => {
      if (url.includes("/tu-cielo/lugares")) return { ok: true, json: async () => LUGARES };
      if (url.includes("/tu-cielo/observaciones")) return { ok: true, json: async () => ({ total: 0, por_categoria: {} }) };
      return { ok: true, json: async () => conFoto };
    }));
    const { container } = render(<MemoryRouter><TuCielo /></MemoryRouter>);
    const entrada = container.querySelector("input[type=file]") as HTMLInputElement;
    fireEvent.change(entrada, { target: { files: [new File(["x"], "cielo.jpg", { type: "image/jpeg" })] } });
    fireEvent.click(screen.getByText("Analizar mi cielo"));
    await waitFor(() => expect(screen.getByText(/En tu foto, hacia el sur, 60° sobre el horizonte/)).toBeTruthy());
    expect(screen.getByText(/Ballena · Piscis · Acuario · Saturno · la Luna · 12 objetos de SothiX/)).toBeTruthy();
    expect(screen.getByText(/a 34° hacia el sureste, en Sagitario/)).toBeTruthy();
    expect(screen.getByText(/68° sureste · brillo 0.8 · a simple vista · en tu foto/)).toBeTruthy();
  });

  it("dice_cuando_la_foto_no_es_el_cielo", async () => {
    // Tres 422 distintos: «no es el cielo» (no_es_cielo), «faltan datos» (faltan, en la prueba de arriba) y validación (solo detail).
    const respuestas = [
      { no_es_cielo: true, detail: "Esto no parece el cielo…", razones: ["Casi no hay zonas oscuras.", "Tiene muchos bordes rectos."] },
      { detail: "La foto pesa más de 5 MB." },
    ];
    vi.stubGlobal("fetch", vi.fn(async (url: string) => {
      if (url.includes("/tu-cielo/lugares")) return { ok: true, json: async () => LUGARES };
      if (url.includes("/tu-cielo/observaciones")) return { ok: true, json: async () => ({ total: 0, por_categoria: {} }) };
      const cuerpo = respuestas.shift();
      return { ok: false, status: 422, json: async () => cuerpo };
    }));
    const { container } = render(<MemoryRouter><TuCielo /></MemoryRouter>);
    const entrada = container.querySelector("input[type=file]") as HTMLInputElement;
    fireEvent.change(entrada, { target: { files: [new File(["x"], "techo.jpg", { type: "image/jpeg" })] } });
    fireEvent.click(screen.getByText("Analizar mi cielo"));
    const tarjeta = await screen.findByRole("alert");
    expect(tarjeta.textContent).toContain("Esto no parece el cielo: apunta tu cámara hacia arriba");
    expect(tarjeta.textContent).toContain("Casi no hay zonas oscuras.");
    expect(screen.queryByLabelText(/Fecha y hora/)).toBeNull();  // no se confunde con «faltan»
    // «Probar otra foto» elige otra y quita la tarjeta.
    const otra = screen.getByText("Probar otra foto").querySelector("input") as HTMLInputElement;
    fireEvent.change(otra, { target: { files: [new File(["y"], "cielo.jpg", { type: "image/jpeg" })] } });
    expect(screen.queryByText(/Esto no parece el cielo/)).toBeNull();
    // Un 422 de validación (solo detail) se muestra como aviso, sin la tarjeta.
    fireEvent.click(screen.getByText("Analizar mi cielo"));
    await waitFor(() => expect(screen.getByRole("alert").textContent).toBe("La foto pesa más de 5 MB."));
    expect(screen.queryByText(/Esto no parece el cielo/)).toBeNull();
  });

  it("no_se_rompe_si_la_api_es_de_una_version_anterior", async () => {
    // Una API sin reiniciar no manda planetas, en_tu_foto ni la constelación de la Luna: la página debe seguir de pie.
    const cieloViejo: Partial<typeof RESULTADO.cielo> = { ...RESULTADO.cielo };
    delete cieloViejo.planetas; delete cieloViejo.en_tu_foto;
    const viejo = { ...RESULTADO, cielo: { ...cieloViejo, luna: { alt: -77, az: 235, iluminacion: 0.01, direccion: "suroeste", sobre_horizonte: false } } };
    vi.stubGlobal("fetch", vi.fn(async (url: string) => {
      if (url.includes("/tu-cielo/lugares")) return { ok: true, json: async () => LUGARES };
      if (url.includes("/tu-cielo/observaciones")) return { ok: true, json: async () => ({ total: 0, por_categoria: {} }) };
      return { ok: true, json: async () => viejo };
    }));
    const { container } = render(<MemoryRouter><TuCielo /></MemoryRouter>);
    const entrada = container.querySelector("input[type=file]") as HTMLInputElement;
    fireEvent.change(entrada, { target: { files: [new File(["x"], "cielo.jpg", { type: "image/jpeg" })] } });
    fireEvent.click(screen.getByText("Analizar mi cielo"));
    await waitFor(() => expect(screen.getByText(RESULTADO.resumen)).toBeTruthy());
    expect(screen.getByText("Sin datos de planetas.")).toBeTruthy();
  });
});
