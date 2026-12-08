import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import TuCielo from "../pages/TuCielo";

afterEach(() => vi.restoreAllMocks());

const LUGARES = [{ id: "tesh", nombre: "TESH (Huixquilucan)", estado: "Estado de México", lat: 19.36, lon: -99.35, elev: 2700, zona: "America/Mexico_City" }];
const RESULTADO = {
  resumen: "Noche astronómica, 40 estrellas detectadas, cielo rural. Sobre ti: Orión, Toro.", notas: [], aviso_objetos: null,
  limites: ["No identifica cada estrella de la foto."], guardada: null,
  metadatos: { fecha: "2026-12-07T23:00:00-06:00", lat: 19.36, lon: -99.35, alt_m: 2700, rumbo: null, focal_35mm: 26, camara: null, origen: "formulario", campo_deg: 69.4 },
  cielo: { fase: "noche astronómica", fase_clave: "noche", momento_local: "2026-12-07T23:00:00-06:00",
    sol: { alt: -69, az: 257, direccion: "oeste" }, luna: { alt: -77, az: 235, iluminacion: 0.01, direccion: "suroeste", sobre_horizonte: false },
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
    expect(screen.getByText("¿Qué tan oscuro está tu cielo?")).toBeTruthy();
    expect(screen.getByText(/están ahí aunque tu cámara no los vea/)).toBeTruthy();
  });
});
