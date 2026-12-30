import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import axe from "axe-core";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { conReintento, ErrorApi, explicarFalla, type Resultado } from "../api";
import { Etiquetador } from "../components/Etiquetador";
import { Explicacion, Recomendacion } from "../components/Explicacion";
import { Modal } from "../components/Modal";
import { ProveedorSesion } from "../components/Sesion";
import { Visor } from "../components/Visor";
import Analizar from "../pages/Analizar";
import ComoFunciona from "../pages/ComoFunciona";
import Entrenamiento from "../pages/Entrenamiento";
import Inicio from "../pages/Inicio";
import { RESULTADO, SOLO_LUNA, CON_SOL, fetchFalso } from "./datos";

afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

async function sinViolaciones(el: Element) {
  const r = await axe.run(el, { rules: { "color-contrast": { enabled: false }, region: { enabled: false } } });
  return r.violations.map((v) => `${v.id}: ${v.help} (${v.nodes.map((n) => n.html.slice(0, 80)).join(" | ")})`);
}

// jsdom no trae PointerEvent: sin él, los eventos de puntero llegan sin coordenadas.
if (!("PointerEvent" in window)) {
  class EventoPuntero extends MouseEvent {
    pointerId: number;
    constructor(tipo: string, init: PointerEventInit = {}) { super(tipo, init); this.pointerId = init.pointerId ?? 0; }
  }
  (window as unknown as { PointerEvent: typeof EventoPuntero }).PointerEvent = EventoPuntero;
}

const LUGARES = [{ id: "tesh", nombre: "TESH (Huixquilucan)", estado: "Estado de México", lat: 19.36, lon: -99.35, elev: 2700, zona: "America/Mexico_City" }];

describe("visor", () => {
  it("dibuja_las_capas_y_se_prenden_y_apagan", () => {
    const { container } = render(<Visor r={RESULTADO} />);
    expect(container.querySelectorAll(".capa-lineas polyline").length).toBe(2);
    expect(screen.getByText("Orión")).toBeTruthy();
    expect(screen.getByText("Betelgeuse")).toBeTruthy();
    expect(screen.getByText("Júpiter")).toBeTruthy();
    expect(container.querySelector(".capa-horizonte")).toBeTruthy();
    // Apagar «Constelaciones» quita las líneas; «Lo que no es cielo» empieza apagado y al prenderlo sale 1 cuadrito.
    fireEvent.click(screen.getByLabelText("Constelaciones"));
    expect(container.querySelectorAll(".capa-lineas polyline").length).toBe(0);
    expect(container.querySelectorAll(".capa-no-cielo rect").length).toBe(0);
    fireEvent.click(screen.getByLabelText("Lo que no es cielo"));
    expect(container.querySelectorAll(".capa-no-cielo rect").length).toBe(1);
  });

  it("circulo_lleno_lo_que_vio_y_punteado_lo_que_calculo", () => {
    const { container } = render(<Visor r={RESULTADO} />);
    expect(container.querySelectorAll(".capa-planetas circle.visto").length).toBe(1);
    expect(container.querySelectorAll(".capa-planetas circle.calculado").length).toBe(1);
    expect(screen.getByText(/Marte: debería estar aquí, pero no se ve/)).toBeTruthy();
    fireEvent.click(screen.getByLabelText("Sol, Luna y planetas"));
    expect(container.querySelector(".capa-planetas")).toBeNull();
    expect(screen.queryByText(/debería estar aquí/)).toBeNull();
  });

  it("si_son_varios_los_calculados_lo_dice_en_plural", () => {
    render(<Visor r={{ ...RESULTADO, astros: RESULTADO.astros.map((a) => ({ ...a, visto: false })) }} />);
    expect(screen.getByText(/deberían estar aquí, pero no se ven\. Solo los calculé/)).toBeTruthy();
    expect(screen.queryByText(/debería estar aquí/)).toBeNull();
  });

  it("la_luna_se_marca_aunque_no_se_reconozcan_estrellas", () => {
    const { container } = render(<Visor r={SOLO_LUNA} />);
    const c = container.querySelector(".capa-planetas circle.moon.visto") as SVGCircleElement;
    expect([c.getAttribute("cx"), c.getAttribute("cy")]).toEqual(["500", "300"]);
    expect(Number(c.getAttribute("r"))).toBeGreaterThan(30);                    // la rodea, no la tapa
    expect(screen.getByText("¿Luna?")).toBeTruthy();                            // «parece» no es «es»
    expect(screen.queryByText(/debería estar aquí/)).toBeNull();
  });

  it("los_nombres_junto_a_la_orilla_no_salen_cortados", () => {
    const orilla = { ...RESULTADO.capas!, constelaciones: [{ ...RESULTADO.capas!.constelaciones[0], nombre: "Reloj", x: RESULTADO.ancho - 2, y: 3 }] };
    render(<Visor r={{ ...RESULTADO, capas: orilla }} />);
    const t = screen.getByText("Reloj"), tam = Number(t.getAttribute("font-size"));
    expect(Number(t.getAttribute("x")) + 0.3 * tam * "Reloj".length).toBeLessThanOrEqual(RESULTADO.ancho);   // centrado
    expect(Number(t.getAttribute("y"))).toBeGreaterThanOrEqual(tam);
  });

  it("la_posicion_estimada_con_la_brujula_se_marca_como_tal", () => {
    render(<Visor r={{ ...RESULTADO, reconocida: false, modo: "estimada con la brújula", estrellas: [] }} />);
    expect(screen.getByText(/Posición estimada con la brújula/)).toBeTruthy();
  });
});

describe("analizar", () => {
  it("envia_la_foto_y_muestra_el_resultado_con_los_6_pasos", async () => {
    let enviado: FormData | null = null;
    vi.stubGlobal("fetch", vi.fn(fetchFalso({
      "/api/v1/lugares": LUGARES,
      "/api/v1/analisis": (init?: RequestInit) => { enviado = init?.body as FormData; return { estado: 200, cuerpo: RESULTADO }; },
    })));
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }));
    Element.prototype.scrollIntoView = () => undefined;
    const { container } = render(<MemoryRouter><Analizar /></MemoryRouter>);
    const archivo = new File([new Uint8Array([255, 216, 255])], "cielo.jpg", { type: "image/jpeg" });
    fireEvent.change(container.querySelector("input[type=file]") as HTMLInputElement, { target: { files: [archivo] } });
    await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Estás viendo a Orión."));
    expect(enviado).not.toBeNull();
    expect((enviado as unknown as FormData).get("foto")).toBeTruthy();
    expect((enviado as unknown as FormData).get("compartir_lugar")).toBe("false");   // el lugar se guarda solo con permiso
    expect(screen.getByText("¿Cómo lo hizo?")).toBeTruthy();
    for (const t of ["Leer la foto", "Separar el cielo", "Encontrar las estrellas", "Reconocer las estrellas", "Dibujar y evaluar", "Explicar y recomendar"]) {
      expect(screen.getAllByText(t).length).toBeGreaterThan(0);
    }
    expect(screen.getByText(/se exige 10\^9 a ciegas/)).toBeTruthy();       // paso 4: la regla de Bayes
    expect(screen.getByText(/fuerza 0[.,]70/)).toBeTruthy();                      // paso 5: la regla difusa que disparó
    // Lo que recomienda y por qué; en el paso 6, las reglas que se cumplieron, primero la que más pesó.
    expect(screen.getByText("Busca a Sirio.").parentElement?.textContent).toContain("Por qué: En tu foto, el cinturón de Orión apunta hacia ahí.");
    expect([...container.querySelectorAll(".pasos li:last-child .reglas li")].map((x) => x.textContent)).toEqual([
      "Si una figura de la foto apunta hacia ella → conviene 1.00fuerza 1.00", "Si brilla mucho y está a media altura → conviene 0.70fuerza 0.60"]);
    expect(screen.getByText(/análisis n.º 41 guardado/)).toBeTruthy();
    expect(await sinViolaciones(container)).toEqual([]);
  });

  it("si_es_la_luna_dice_como_lo_supo_y_pregunta_lo_que_falta", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({ "/api/v1/lugares": LUGARES, "/api/v1/analisis": SOLO_LUNA })));
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }));
    Element.prototype.scrollIntoView = () => undefined;
    const { container } = render(<MemoryRouter><Analizar /></MemoryRouter>);
    fireEvent.change(container.querySelector("input[type=file]") as HTMLInputElement, { target: { files: [new File(["x"], "luna.jpg", { type: "image/jpeg" })] } });
    await waitFor(() => expect(screen.getByRole("status").textContent).toContain("Parece la Luna"));
    expect(screen.getByText(/Es la única luz grande rodeada de puro cielo/)).toBeTruthy();
    expect(screen.getByText(/¿Cuándo y dónde la tomaste\?/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Escribir la fecha y el lugar" }));
    expect(document.activeElement).toBe(screen.getByLabelText(/Fecha y hora en que se tomó/));
    expect(await sinViolaciones(container)).toEqual([]);
  });

  it("de_dia_reconoce_el_sol_y_avisa_que_no_se_mire_directo", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({ "/api/v1/lugares": LUGARES, "/api/v1/analisis": CON_SOL })));
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }));
    Element.prototype.scrollIntoView = () => undefined;
    const { container } = render(<MemoryRouter><Analizar /></MemoryRouter>);
    fireEvent.change(container.querySelector("input[type=file]") as HTMLInputElement, { target: { files: [new File(["x"], "dia.jpg", { type: "image/jpeg" })] } });
    await waitFor(() => expect(screen.getByRole("status").textContent).toContain("Casi seguro es el Sol"));
    expect(screen.getByText(/Nunca lo mires directo/)).toBeTruthy();
    expect(screen.getByText(/Su luz se parece mucho a la del Sol/)).toBeTruthy();
    expect(container.querySelectorAll(".capa-planetas circle.sun.visto").length).toBe(2);      // en la foto grande y en el paso 4
    expect(screen.queryByText(/orientaciones en/)).toBeNull();                                 // de día no se buscan estrellas
    expect(screen.getByText("No se hizo: el análisis se detuvo antes.")).toBeTruthy();         // el paso 5
    expect(await sinViolaciones(container)).toEqual([]);
  });

  it("muestra_el_mensaje_del_servidor_si_la_foto_no_sirve", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({
      "/api/v1/lugares": LUGARES,
      "/api/v1/analisis": () => ({ estado: 415, cuerpo: { detail: "Tipo de archivo no soportado: sube una foto JPEG, PNG o WebP." } }),
    })));
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }));
    const { container } = render(<MemoryRouter><Analizar /></MemoryRouter>);
    fireEvent.change(container.querySelector("input[type=file]") as HTMLInputElement, { target: { files: [new File(["x"], "a.gif", { type: "image/gif" })] } });
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("Tipo de archivo no soportado"));
  });
});

describe("explicación y recomendaciones", () => {
  const pintar = (cambio: Partial<Resultado["explicacion"]>) =>
    render(<MemoryRouter><Explicacion r={{ ...RESULTADO, explicacion: { ...RESULTADO.explicacion, ...cambio } }} escribirDatos={() => undefined} /></MemoryRouter>);

  it("la_ficha_aprobada_sale_con_su_fuente", () => {
    const ficha = { clave: "Ori", nombre: "Orión", que_es: "Es un cazador.", como_encontrarla: "Busca tres estrellas en fila.", dato: "Betelgeuse es roja.", fuente: "NOIRLab", fuente_url: "https://noirlab.edu/x/" };
    pintar({ ficha });
    expect(screen.getByText(/Busca tres estrellas en fila\. Betelgeuse es roja\./)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Fuente" }).getAttribute("href")).toBe("https://noirlab.edu/x/");
  });

  it("avisa_si_los_datos_no_cuadran_y_da_un_consejo", () => {
    pintar({ aviso: "La fecha o el lugar no cuadran con la foto.", consejos: [{ texto: "Aléjate de los focos y verás más estrellas.", medido: "índice 0.2" }] });
    expect(screen.getByText("La fecha o el lugar no cuadran con la foto.")).toBeTruthy();
    expect(screen.getByText("Para la próxima foto:").parentElement?.textContent).toContain("Aléjate de los focos");
  });

  it("sin_lugar_dice_cual_supuso", async () => {
    const { container } = render(<Recomendacion noche={{ ...RESULTADO.recomendacion, cuando: "Esta noche, a las 9", lugar: "Ciudad de México", lugar_supuesto: true, nota: "Supuse que miras desde Ciudad de México." }} />);
    expect(screen.getByText("Esta noche, a las 9. Supuse que miras desde Ciudad de México.")).toBeTruthy();
    expect(container.querySelectorAll(".recomendadas li").length).toBe(2);
    expect(await sinViolaciones(container)).toEqual([]);
  });

  it("si_no_hay_nada_que_recomendar_lo_dice", () => {
    render(<Recomendacion noche={{ ...RESULTADO.recomendacion, lista: [] }} />);
    expect(screen.getByText(/no hay nada que se vea bien/)).toBeTruthy();
  });
});

describe("cuando algo falla", () => {
  it("si_se_corta_la_red_reintenta_una_vez_con_la_misma_foto", async () => {
    let veces = 0;
    const servidor = fetchFalso({ "/api/v1/lugares": LUGARES, "/api/v1/analisis": RESULTADO });
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      if (url.startsWith("/api/v1/analisis") && ++veces === 1) throw new TypeError("Failed to fetch");
      return servidor(url, init);
    }));
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }));
    Element.prototype.scrollIntoView = () => undefined;
    const { container } = render(<MemoryRouter><Analizar /></MemoryRouter>);
    fireEvent.change(container.querySelector("input[type=file]") as HTMLInputElement, { target: { files: [new File(["x"], "a.jpg", { type: "image/jpeg" })] } });
    await waitFor(() => expect(screen.getByText(/Lo intento otra vez/)).toBeTruthy());
    await waitFor(() => expect(screen.getByRole("status").textContent).toContain("Estás viendo a Orión"), { timeout: 5000 });
    expect(veces).toBe(2);
  }, 8000);

  it("si_vuelve_a_fallar_conserva_la_foto_y_ofrece_otro_intento", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({ "/api/v1/lugares": LUGARES, "/api/v1/analisis": () => ({ estado: 502, cuerpo: null }) })));
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }));
    const { container } = render(<MemoryRouter><Analizar /></MemoryRouter>);
    fireEvent.change(container.querySelector("input[type=file]") as HTMLInputElement, { target: { files: [new File(["x"], "a.jpg", { type: "image/jpeg" })] } });
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("se está actualizando"), { timeout: 5000 });
    expect(screen.getByRole("button", { name: "Intentar otra vez" })).toBeTruthy();
    expect(screen.getByText("a.jpg")).toBeTruthy();
  }, 8000);

  it("dice_que_paso_y_no_repite_lo_que_no_tiene_remedio", async () => {
    expect(explicarFalla(new ErrorApi(413, "Error 413", null))).toContain("15 MB");
    expect(explicarFalla(new ErrorApi(500, "Error 500", null))).toContain("Algo falló en el servidor");
    expect(explicarFalla(new ErrorApi(415, "Sube una foto JPEG", null))).toBe("Sube una foto JPEG");
    expect(explicarFalla(new TypeError("Failed to fetch"))).toContain("Se cortó la conexión");
    vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
    expect(explicarFalla(new TypeError("Failed to fetch"))).toContain("No hay internet");
    const pedir = vi.fn(async () => { throw new ErrorApi(413, "x", null); });
    await expect(conReintento(pedir, () => undefined, 0)).rejects.toThrow();
    expect(pedir).toHaveBeenCalledTimes(1);
  });
});

describe("páginas", () => {
  it("una_direccion_que_no_existe_lo_dice_y_entrar_no_esta_en_el_menu", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({})));
    vi.stubGlobal("matchMedia", () => ({ matches: false, addListener: () => undefined, addEventListener: () => undefined, removeEventListener: () => undefined }));
    window.history.pushState({}, "", "/no-hay-nada");
    render(<App />);
    await waitFor(() => expect(screen.getByText("Esta página no existe")).toBeTruthy());
    expect(screen.getByRole("link", { name: "Volver al inicio" }).getAttribute("href")).toBe("/");
    expect(screen.queryByText("Entrar")).toBeNull();
    expect(screen.getByRole("link", { name: "Zona del equipo" }).getAttribute("href")).toBe("/entrenamiento");
  });

  it("inicio_tiene_una_sola_accion_principal_y_los_6_pasos", async () => {
    const { container } = render(<MemoryRouter><Inicio /></MemoryRouter>);
    expect(container.querySelectorAll(".btn.primary").length).toBe(1);
    expect(screen.getByRole("link", { name: "Subir una foto" }).getAttribute("href")).toBe("/analizar");   // una computadora no tiene brújula
    expect(container.querySelectorAll(".pasos-inicio li").length).toBe(6);
    expect(await sinViolaciones(container)).toEqual([]);
  });

  it("como_funciona_muestra_los_modelos_y_las_metricas_medidas", async () => {
    const MET = { exactitud: 0.93, precision: 0.95, sensibilidad: 0.94, f1: 0.945, iou: 0.9, matriz: [[100, 7], [6, 300]], validacion: { exactitud: 0.917, vueltas: [0.9, 0.934] }, por_escena: { techo: { fotos: 2, exactitud: 0.91, iou: 0.88 } } };
    const MODELOS = [
      { id: 3, tipo: "bosque_aleatorio", nombre: "Bosque aleatorio", version: 1, creado: "2026-12-26T10:00:00", exactitud: 0.93, iou: 0.9, precision: 0.95, sensibilidad: 0.94, fotos_entrenamiento: 30, fotos_prueba: 10, metricas: MET, activo: true },
      { id: 1, tipo: "regla", nombre: "Regla escrita a mano", version: 1, creado: "2026-12-26T10:00:00", exactitud: 0.8, iou: 0.7, precision: 0.75, sensibilidad: 0.99, fotos_entrenamiento: 30, fotos_prueba: 10, metricas: MET, activo: false },
    ];
    const g = { casos: 100, reconocidos: 98, tasa: 0.98, equivocados: 0, tasa_10: 1, casos_10: 80, error_px_medio: 0.6 };
    const ex = (fotos: number, reconocidas: number) => ({ fotos, reconocidas, correctas: reconocidas, equivocadas: 0 });
    const REC = { fecha: "2026-12-26", semilla: 7, simulados: { ...g, por_estrellas: [{ desde: 5, hasta: 9, casos: 20, tasa: 0.9 }] }, con_brujula: g, con_techos: { ...g, iou_cielo: 0.9 }, espejo: { simulados: { casos: 50, aceptados: 0, mayor_evidencia: 3 }, fotos: { casos: 25, aceptados: 0, mayor_evidencia: 2 } },
      reales: { fotos: 15, reconocidas: 6 }, tiempos: { fotos: 5, medio: 1.4, maximo: 4.2 },
      examen: { aptas: ex(8, 6), no_aptas: ex(2, 0), celular: ex(8, 6), camara: ex(0, 0) },
      luna: { examen: { lunas: 20, focos: 15, solo_foto: { reconocidas: 13, otra_luz: 0, focos_parece: 4, focos_seguro: 0 }, con_fecha: { reconocidas: 14, otra_luz: 0, focos_parece: 5, focos_seguro: 0 } } },
      sol: { soles: 18, otras: 16, solo_foto: { reconocidos: 12, otra_luz: 0, otras_parece: 3, otras_seguro: 0 }, sin_datos: { reconocidos: 11, otra_luz: 0, otras_parece: 2, otras_seguro: 0 }, con_fecha: { reconocidos: 12, otra_luz: 0, otras_parece: 0, otras_seguro: 1 } } };
    vi.stubGlobal("fetch", vi.fn(fetchFalso({
      "/api/v1/modelos": MODELOS, "/metricas/reconocimiento.json": REC,
      "/api/v1/salud/detalle": { estrellas: 5044, constelaciones: 88, analisis: 3, fotos_entrenamiento: 40, cuadritos: 30720, modelo: { id: 3, nombre: "Bosque aleatorio", exactitud: 0.93, version: 1 } },
    })));
    const { container } = render(<MemoryRouter><ComoFunciona /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("el que se usa")).toBeTruthy());
    expect(screen.getByText("93.0 %")).toBeTruthy();
    expect(screen.getByText("Regla escrita a mano")).toBeTruthy();
    expect(screen.getAllByText("91.7 %").length).toBe(2);                    // la validación cruzada de cada modelo
    expect(screen.getByText(/Matriz de confusión/)).toBeTruthy();
    await waitFor(() => expect(screen.getByText("Cielos simulados, a ciegas")).toBeTruthy());
    expect(screen.getByText("6 (75.0 %)")).toBeTruthy();                       // el examen con fotos nuevas
    expect(screen.queryByText(/nuevas aptas, de cámara/)).toBeNull();        // un grupo sin fotos no se muestra
    for (const t of ["13 de 20", "14 de 20", "4 de 15", "5 de 15"]) expect(screen.getByText(t)).toBeTruthy();   // la Luna y los focos
    for (const t of ["11 de 18", "3 de 16", "2 de 16"]) expect(screen.getByText(t)).toBeTruthy();            // el Sol y lo que se le parece
    expect(screen.getByText(/Aceptó 0 de 50 cielos simulados en espejo y 0 de 25 fotos reales/)).toBeTruthy();
    await waitFor(() => expect(screen.getByText(/5.044 estrellas|5,044 estrellas|5 044 estrellas/)).toBeTruthy());
    expect(await sinViolaciones(container)).toEqual([]);
  });

  it("las_fotos_de_entrenamiento_piden_sesion", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({ "/api/v1/auth/yo": () => ({ estado: 401, cuerpo: { detail: "Inicia sesión para continuar" } }) })));
    render(<MemoryRouter><ProveedorSesion><Entrenamiento /></ProveedorSesion></MemoryRouter>);
    await waitFor(() => expect(screen.getByText(/hay que iniciar sesión/)).toBeTruthy());
    expect(screen.getByRole("button", { name: "Entrar" })).toBeTruthy();
  });

  it("con_sesion_lista_las_fotos_del_conjunto", async () => {
    const FOTO = { id: 5, archivo: "wikimedia/x.jpg", fuente: "wikimedia", autor: "A", licencia: "CC0", url_origen: "", escena: "techo", grupo: "A", conjunto: "prueba", ancho: 64, alto: 64, revisada: "2026-12-26T10:00:00", revisada_por: null as string | null, bloques: 4, imagen: "/api/v1/entrenamiento/fotos/5/imagen", rumbo: null, altura: null, giro: null, fecha_foto: null };
    vi.stubGlobal("fetch", vi.fn(fetchFalso({
      "/api/v1/auth/yo": { usuario: "demo", nombre: "Demo", admin: false },
      "/api/v1/entrenamiento/fotos": { resumen: { total: 3, revisadas: 1, prueba: 1, escenas: { techo: 3 } }, fotos: [{ ...FOTO, id: 7, conjunto: "entrenamiento" }, FOTO, { ...FOTO, id: 6, revisada_por: "Demo" }] },
    })));
    const { container } = render(<MemoryRouter><ProveedorSesion><Entrenamiento /></ProveedorSesion></MemoryRouter>);
    await waitFor(() => expect(container.querySelectorAll(".galeria li").length).toBe(3));
    expect(screen.getAllByText(/Con techos · prueba/).length).toBe(2);
    expect(await sinViolaciones(container)).toEqual([]);
    // Con marcas propuestas pero sin que las mire nadie del equipo sigue «por revisar»; primero van las de prueba.
    fireEvent.click(screen.getByRole("button", { name: /Por revisar/ }));
    expect([...container.querySelectorAll(".galeria a")].map((a) => a.getAttribute("href"))).toEqual(["/entrenamiento/5", "/entrenamiento/7"]);
    expect(await sinViolaciones(container)).toEqual([]);
  });
});

describe("iniciar sesión", () => {
  it("se_escribe_letra_por_letra_sin_perder_el_foco", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({ "/api/v1/auth/yo": () => ({ estado: 401, cuerpo: { detail: "Inicia sesión para continuar" } }) })));
    render(<MemoryRouter><ProveedorSesion><Entrenamiento /></ProveedorSesion></MemoryRouter>);
    fireEvent.click(await screen.findByRole("button", { name: "Entrar" }));
    const usuario = screen.getByLabelText("Usuario") as HTMLInputElement;
    await waitFor(() => expect(document.activeElement).toBe(usuario));          // al abrir, listo para escribir
    for (const campo of [usuario, screen.getByLabelText("Contraseña") as HTMLInputElement]) {
      campo.focus();
      for (const letra of "abcdefghijkl") {
        fireEvent.change(campo, { target: { value: campo.value + letra } });
        await new Promise((r) => setTimeout(r, 30));                            // el foco se movía 20 ms después
        expect(document.activeElement).toBe(campo);
      }
      expect(campo.value).toBe("abcdefghijkl");
    }
  });
});

describe("etiquetador", () => {
  it("pintar_con_el_dedo_cambia_los_cuadritos_y_se_guarda", async () => {
    const FICHA = { id: 5, archivo: "x.jpg", fuente: "propia", autor: "Demo", licencia: "Propia", url_origen: "", escena: "techo", grupo: "propias 2026-12-28", conjunto: "entrenamiento", ancho: 64, alto: 64, revisada: null, revisada_por: null, bloques: 4, imagen: "/x", rumbo: null, altura: null, giro: null, fecha_foto: null, filas: 2, columnas: 2, bloque: 32, cielo: [[1, 1], [1, 1]] };
    let guardado: unknown = null;
    vi.stubGlobal("fetch", vi.fn(fetchFalso({
      "/api/v1/entrenamiento/fotos/5/bloques": (init?: RequestInit) => { guardado = JSON.parse(String(init?.body)); return { estado: 200, cuerpo: { ok: true, cielo: 3, total: 4 } }; },
      "/api/v1/entrenamiento/fotos/5": FICHA,
    })));
    const siguiente = vi.fn();
    const { container } = render(<MemoryRouter><Routes><Route path="*" element={<Etiquetador id={5} siguiente={siguiente} borrada={() => undefined} />} /></Routes></MemoryRouter>);
    await waitFor(() => expect(screen.getByText(/4 de 4 cuadritos son cielo/)).toBeTruthy());
    const svg = container.querySelector(".lienzo-etiquetas svg") as SVGSVGElement;
    svg.getBoundingClientRect = () => ({ left: 0, top: 0, width: 64, height: 64, right: 64, bottom: 64, x: 0, y: 0, toJSON: () => ({}) });
    (svg as unknown as { setPointerCapture: () => void }).setPointerCapture = () => undefined;
    // Empezar sobre cielo (abajo a la izquierda) pinta «no es cielo».
    fireEvent.pointerDown(svg, { clientX: 10, clientY: 50, pointerId: 1 });
    fireEvent.pointerUp(svg, { pointerId: 1 });
    await waitFor(() => expect(screen.getByText(/3 de 4 cuadritos son cielo/)).toBeTruthy());
    expect(container.querySelectorAll("rect.nc").length).toBe(1);
    fireEvent.click(screen.getByText("Deshacer"));
    await waitFor(() => expect(container.querySelectorAll("rect.nc").length).toBe(0));
    fireEvent.pointerDown(svg, { clientX: 10, clientY: 50, pointerId: 2 });
    fireEvent.click(screen.getByText("Guardar y seguir"));
    await waitFor(() => expect(siguiente).toHaveBeenCalled());
    expect(guardado).toEqual({ cielo: [[1, 1], [0, 1]], escena: "techo" });
  });

  it("la_ventana_se_cierra_con_esc_y_atrapa_el_foco", async () => {
    const cerrar = vi.fn();
    render(<Modal abierto cerrar={cerrar} titulo="Prueba"><button>uno</button><button>dos</button></Modal>);
    const dialogo = screen.getByRole("dialog");
    expect(dialogo.getAttribute("aria-modal")).toBe("true");
    expect(await sinViolaciones(dialogo)).toEqual([]);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(cerrar).toHaveBeenCalled();
  });
});
