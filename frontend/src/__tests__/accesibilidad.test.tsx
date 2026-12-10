import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import axe from "axe-core";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Modal } from "../components/Modal";
import ComoPiensa from "../pages/ComoPiensa";

afterEach(() => vi.restoreAllMocks());

async function sinViolaciones(el: Element) {
  const r = await axe.run(el, { rules: { "color-contrast": { enabled: false }, region: { enabled: false } } });
  return r.violations.map((v) => `${v.id}: ${v.help}`);
}

const RECORRIDO = {
  candidato_id: 7, oid: "ZTF26aaaaaaa", clase: { codigo: "SNIa", es: "Supernova tipo Ia", que_es: "" },
  pasos: [1, 2, 3, 4, 5, 6, 7].map((n) => ({ n, materia: n <= 4 ? "VCML" : "IA", titulo: `Paso ${n}`, texto: `Texto ${n}`,
    datos: n === 1 ? { recortes: [] } : n === 2 ? { p_real: 0.9, gradcam: "/x.png" } : n === 3 ? { descripcion: [], curva: [] }
      : n === 4 ? { anomalia: 0.5 } : n === 5 ? { frases: [], reglas: [], difusa: {}, posterior: 0.2 } : n === 6 ? { prioridad: 0.5, posicion: 1, total: 3 } : {} })),
};

const MODELOS = [
  { id: 1, codigo: "vision_cnn", nombre: "Red neuronal", que_hace: "", materia: "VCML", tarea: "vision", linea_base: false, principal: true, metricas: { auc_roc: 0.99 } },
  { id: 2, codigo: "vision_regla_rb", nombre: "Puntaje del telescopio", que_hace: "", materia: "VCML", tarea: "vision", linea_base: true, principal: false, metricas: { auc_roc: 0.96 } },
];

describe("versión 3", () => {
  it("la_ventana_se_cierra_con_esc_y_atrapa_el_foco", async () => {
    const cerrar = vi.fn();
    render(<Modal abierto cerrar={cerrar} titulo="Prueba"><button>uno</button><button>dos</button></Modal>);
    const dialogo = screen.getByRole("dialog");
    expect(dialogo.getAttribute("aria-modal")).toBe("true");
    expect(await sinViolaciones(dialogo)).toEqual([]);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(cerrar).toHaveBeenCalled();
  });

  it("el_recorrido_se_navega_con_teclado_y_salta_al_resultado", async () => {
    // «Cómo funciona» pide el recorrido, la lista de alertas y, para «Los modelos», /modelos.
    vi.stubGlobal("fetch", vi.fn(async (url: string) => ({ ok: true,
      json: async () => (url.includes("/recorrido") ? RECORRIDO : url.includes("/modelos") ? MODELOS : []) })));
    const { container } = render(<MemoryRouter><ComoPiensa /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("Texto 1")).toBeTruthy());
    fireEvent.keyDown(window, { key: "ArrowRight" });  // las flechas ya no escuchan toda la ventana…
    expect(screen.getByText("Texto 1")).toBeTruthy();
    fireEvent.keyDown(screen.getByRole("group", { name: "Recorrido paso a paso" }), { key: "ArrowRight" });  // …solo el recorrido
    await waitFor(() => expect(screen.getByText("Texto 2")).toBeTruthy());
    fireEvent.click(screen.getByText("Saltar al resultado"));
    await waitFor(() => expect(screen.getByText("Resultado", { selector: "h2" })).toBeTruthy());
    expect(screen.getByText("AUC 0.990")).toBeTruthy();  // la tabla corta de «Los modelos»
    expect(await sinViolaciones(container)).toEqual([]);  // axe revisa la página completa
  });
});

describe("en vivo", () => {
  it("el_centro_de_control_muestra_datos_reales_o_dice_que_no_hay", async () => {
    const { default: Vivo } = await import("../pages/Vivo");
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, json: async () => ({}) })));
    render(<MemoryRouter><Vivo /></MemoryRouter>);
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("no hay datos en vivo"));
  });
});

describe("explorador del cielo", () => {
  it("proyecta_la_esfera_y_el_horizonte_correctamente", async () => {
    const { proyectar, horizonteARaDec } = await import("../pages/Explorador");
    expect(proyectar(100, 20, 100, 20)).toEqual([-0, 0]);
    const lado = proyectar(190, 0, 100, 0)!;
    expect(Math.abs(Math.abs(lado[0]) - 1)).toBeLessThan(1e-9);
    expect(proyectar(280, 0, 100, 0)).toBeNull(); // detrás de la esfera
    const [, dec] = horizonteARaDec(0, 31, 50); // el norte del horizonte tiene declinación 90° − latitud
    expect(Math.abs(dec - 59)).toBeLessThan(1e-6);
  });
});

describe("pregúntale", () => {
  it("muestra_la_respuesta_con_sus_fuentes", async () => {
    const { default: Preguntale } = await import("../pages/Preguntale");
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, json: async () => ({ conversacion: "c1", respuesta: "No lo sé.", intencion: "no_lo_se", confianza: 0.2, fuentes: [{ tipo: "Glosario de SothiX", detalle: "x" }], elementos: [], traza: ["Normalización"], sugerencias: [] }) })));
    render(<MemoryRouter><Preguntale /></MemoryRouter>);
    fireEvent.change(screen.getByLabelText("Tu pregunta"), { target: { value: "¿capital de Francia?" } });
    fireEvent.click(screen.getByText("Preguntar"));
    await waitFor(() => expect(screen.getByText("No lo sé.")).toBeTruthy());
    expect(screen.getByText(/De dónde sale/)).toBeTruthy();
  });
});

describe("extras", () => {
  it("el_modo_presentacion_guia_paso_a_paso", async () => {
    const { ProveedorPresentacion, usePresentacion } = await import("../components/Presentacion");
    function Boton() { const { iniciar } = usePresentacion(); return <button onClick={iniciar}>empezar</button>; }
    render(<MemoryRouter><ProveedorPresentacion><Boton /></ProveedorPresentacion></MemoryRouter>);
    fireEvent.click(screen.getByText("empezar"));
    expect(screen.getByText("1 · Mira tu cielo")).toBeTruthy();
    fireEvent.click(screen.getByText("Siguiente →"));
    expect(screen.getByText("2 · Las supernovas por revisar")).toBeTruthy();
    fireEvent.click(screen.getByText("Salir"));
    expect(screen.queryByLabelText("Modo presentación")).toBeNull();
  });

  it("el_sonido_esta_apagado_por_defecto", async () => {
    const { SonidoCurva } = await import("../components/Sonido");
    vi.stubGlobal("AudioContext", class { currentTime = 0; destination = {}; close() { return Promise.resolve(); } });
    render(<SonidoCurva datos={[0, 1, 2, 3].map((i) => ({ mjd: i, mag: 18 + i / 10 }))} />);
    const b = screen.getByText("♪ Escuchar la curva");
    expect(b.getAttribute("aria-pressed")).toBe("false");
  });
});

describe("rubin", () => {
  it("la_curva_de_luz_distingue_los_seis_filtros_de_rubin", async () => {
    const { CurvaLuz } = await import("../components/CurvaLuz");
    const datos = ["u", "g", "r", "i", "z", "y"].flatMap((b, k) => [0, 1].map((t) => ({ mjd: 61300 + t + k, mag: 21 + k * 0.1, err: 0.05, banda: b })));
    const { container } = render(<CurvaLuz datos={datos} />);
    for (const b of ["u", "g", "r", "i", "z", "y"]) expect(container.textContent).toContain(`banda ${b}`);
    expect(await sinViolaciones(container)).toEqual([]);
  });

  it("el_centro_en_vivo_ofrece_ingerir_de_rubin", async () => {
    const { default: Vivo } = await import("../pages/Vivo");
    const M = { peticiones_minuto: 0, latencia_ms: null, limite_propio_minuto: 400, limite_explicacion: "", esperas_10min: 0, segundos_espera_10min: 0,
      errores_10min: [], inferencias_segundo: 0, ms_por_inferencia: null, filas: {}, objetos_nuevos_10min: 0, ultima_peticion: null, modelo_vision: null,
      ingesta: { activa: false, fase: "en espera", total: 0, hechos: 0, nuevos: 0, error: null, fin: null, survey: null } };
    const llamadas: string[] = [];
    vi.stubGlobal("fetch", vi.fn(async (url: string) => { llamadas.push(url); return { ok: true, json: async () => (url.includes("/vivo/ingerir") ? { mensaje: "Ingesta de Rubin (LSST) iniciada." } : M) }; }));
    render(<MemoryRouter><Vivo /></MemoryRouter>);
    fireEvent.click(await screen.findByText("Ingerir de Rubin"));
    await waitFor(() => expect(screen.getByRole("status").textContent).toContain("Rubin"));
    expect(llamadas.some((u) => u.includes("survey=rubin"))).toBe(true);
  });
});
