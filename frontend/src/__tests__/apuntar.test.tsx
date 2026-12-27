import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import axe from "axe-core";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Catalogo, CieloAhora } from "../cielo";
import { acomodar, ajustarCon, describir, focal, guiar, objetosDelCielo, paraAjustar } from "../mira";
import Analizar from "../pages/Analizar";
import Apuntar from "../pages/Apuntar";
import { corregir, marcoCamara } from "../sensores";
import { fetchFalso, RESULTADO } from "./datos";

/** Lo que responde GET /cielo para Huixquilucan el 27 de diciembre de 2026 a las 00:10, y cinco estrellas del catálogo. */
const CIELO: CieloAhora = {
  momento: "2026-12-27T00:10:00-06:00", fase: "de noche", fase_clave: "noche", declinacion: 3.97,
  sol: { nombre: "Sol", alt: -82.3, az: 238.2 }, luna: { nombre: "Luna", alt: 37.6, az: 86.2, magnitud: -11.5 },
  planetas: [
    { nombre: "Venus", alt: -50, az: 89.2, magnitud: -4.5, como_verlo: "a simple vista" },
    { nombre: "Marte", alt: 19.4, az: 84.8, magnitud: 0, como_verlo: "a simple vista" },
    { nombre: "Júpiter", alt: 32.1, az: 85.9, magnitud: -2.4, como_verlo: "a simple vista" },
    { nombre: "Urano", alt: 63.3, az: 277.3, magnitud: 5.6, como_verlo: "con binoculares" },
  ],
  local_a_cielo: [[-0.999653, -0.006145, 0.02561], [0.026197, -0.332021, 0.942908], [0.002709, 0.943252, 0.332067]],
};
const estrella = (hip: number, ra: number, dec: number, magnitud: number, nombre: string | null, constelacion: string) => ({ hip, ra, dec, magnitud, color_bv: 0, nombre, constelacion });
const CATALOGO: Catalogo = {
  estrellas: [estrella(49669, 152.093, 11.9672, 1.36, "Régulo", "Leo"), estrella(32349, 101.2872, -16.7161, -1.44, "Sirio", "CMa"),
    estrella(91262, 279.2347, 38.7837, 0.03, "Vega", "Lyr"), estrella(26311, 84.0534, -1.2019, 1.69, null, "Ori")],
  constelaciones: [{ abreviatura: "Leo", nombre: "León", ra_etiqueta: 159, dec_etiqueta: 15, rango: 1 }, { abreviatura: "CMa", nombre: "Can Mayor", ra_etiqueta: 97.5, dec_etiqueta: -26, rango: 1 }],
  lineas: [["Ori", 26311, 32349]],
};
const LUGARES = [{ id: "tesh", nombre: "TESH (Huixquilucan)", estado: "Estado de México", lat: 19.36, lon: -99.35, elev: 2700, zona: "America/Mexico_City" }];
// El celular apunta a la Luna. La brújula dice 82.3° porque señala el norte magnético: faltan los 4° de Huixquilucan.
const A_LA_LUNA = { alpha: 277.7, beta: 127.7, gamma: 0 };
const marco = (alpha = A_LA_LUNA.alpha, beta = A_LA_LUNA.beta, gamma = 0) => corregir(marcoCamara(alpha, beta, gamma), CIELO.declinacion);

describe("mira", () => {
  const objetos = objetosDelCielo(CIELO, CATALOGO);

  it("pone_nombre_a_lo_que_esta_arriba_del_horizonte", () => {
    expect(objetos.map((o) => o.nombre)).toEqual(["Luna", "Júpiter", "Marte", "Urano", "Sirio", "Régulo"]);   // ni el Sol, ni Venus, ni Vega
    expect(describir(objetos[0], false)).toBe("El satélite de la Tierra. Está al este, a media altura.");
    expect(describir(objetos[3], false)).toBe("Un planeta. Solo se ve con binoculares. Está al oeste, muy arriba.");
    expect(describir(objetos[5], true)).toMatch(/^Una estrella de la constelación León\. .*Está ahí, pero de día no se ve\.$/);
    expect(describir(objetos[0], true)).not.toContain("no se ve");
  });

  it("cada_cosa_cae_en_su_lugar_en_una_pantalla_de_360_por_800", () => {
    const f = focal(360, 800, 1080, 1920);
    const donde = Object.fromEntries(acomodar(objetos, marco(), 360, 800, f).map((e) => [e.o.nombre, [e.x, e.y]]));
    for (const [nombre, x, y] of [["Luna", 180, 400], ["Júpiter", 177, 462], ["Marte", 164, 608]] as const) {
      expect(Math.hypot(donde[nombre][0] - x, donde[nombre][1] - y), nombre).toBeLessThan(5);
    }
    expect(donde.Sirio).toBeUndefined();   // queda fuera de la pantalla
    // Con un video horizontal la imagen se recorta más y el lado largo abarca más pantalla.
    expect(focal(360, 800, 640, 480)).toBeCloseTo(f * (4 / 3), 1);
  });

  it("dos_nombres_no_se_enciman", () => {
    const [luna] = objetos, encima = { ...objetos[1], v: luna.v };
    expect(acomodar([luna, encima], marco(), 360, 800, 600).map((e) => !!e.nombre)).toEqual([true, false]);
  });

  it("guia_hacia_lo_mas_cercano_sin_llevar_al_sol", () => {
    const guia = (alpha: number, beta: number, gamma = 0) => { const g = guiar(marco(alpha, beta, gamma), objetos, false); return `${g?.texto}: ${g?.o.nombre}`; };
    expect(guia(330, 128)).toBe("Gira a la derecha: Luna");
    expect(guia(230, 128)).toBe("Gira a la izquierda: Luna");
    expect(guia(277.7, 95)).toBe("Sube el celular: Marte");
    expect(guia(277.7, 170)).toBe("Baja el celular: Luna");
    expect(guia(97.7, 100)).toBe("Date la vuelta: Luna");
    expect(Math.abs(guiar(marco(330, 128), objetos, false)?.flecha ?? 90)).toBeLessThan(25);   // la flecha, hacia la derecha
    // De día solo guía hacia la Luna: es lo único que se ve, y así nadie busca un planeta que está junto al Sol.
    const deDia = objetosDelCielo({ ...CIELO, sol: { nombre: "Sol", alt: 30, az: 100 } }, CATALOGO);
    expect(guiar(marco(277.7, 95), deDia, true)?.o.nombre).toBe("Luna");
    expect(guiar(marco(), deDia.filter((o) => o.nombre !== "Luna"), true)).toBeNull();
  });

  it("ajustar_ofrece_solo_lo_que_esta_a_esa_altura_y_lo_deja_en_el_centro", () => {
    const perdida = marco(230);   // la brújula falla 48°
    expect(paraAjustar(perdida, objetos, false).map((o) => o.nombre)).toEqual(["Luna", "Júpiter", "Régulo"]);   // Marte está más abajo
    const a = ajustarCon(perdida, objetos[0]);
    expect(a.con).toBe("la Luna");
    expect(a.rumbo).toBeCloseTo(-47.8, 0);
    const [luna] = acomodar(objetos, corregir(perdida, a.rumbo, a.altura), 360, 800, 600);
    expect([luna.x, luna.y].map(Math.round)).toEqual([180, 400]);
    expect(paraAjustar(marco(277.7, 95), objetos, false)).toEqual([]);   // a 5° de altura no hay nada brillante
  });
});

describe("apuntar", () => {
  let pistas: { stop: ReturnType<typeof vi.fn> }[];
  const girar = (e: object) => act(() => { window.dispatchEvent(Object.assign(new Event("deviceorientationabsolute"), e)); });
  const empezar = async () => { fireEvent.click(screen.getByRole("button", { name: "Empezar" })); await act(async () => { await Promise.resolve(); }); };

  beforeEach(() => {
    pistas = [];
    vi.stubGlobal("isSecureContext", true);
    vi.stubGlobal("requestAnimationFrame", (f: FrameRequestCallback) => { f(0); return 0; });
    vi.stubGlobal("fetch", vi.fn(fetchFalso({ "/api/v1/cielo": CIELO, "/api/v1/catalogo": CATALOGO, "/api/v1/lugares": LUGARES })));
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }));
    Object.assign(navigator, {
      mediaDevices: { getUserMedia: vi.fn(async () => { const p = { stop: vi.fn() }; pistas.push(p); return { getTracks: () => [p] }; }) },
      geolocation: { watchPosition: (listo: PositionCallback) => { listo({ coords: { latitude: 19.3567, longitude: -99.3512 } } as GeolocationPosition); return 1; }, clearWatch: () => undefined },
    });
    HTMLMediaElement.prototype.play = async () => undefined;
    HTMLCanvasElement.prototype.getContext = (() => null) as never;
    Element.prototype.scrollIntoView = () => undefined;
  });
  afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

  const abrir = () => render(<MemoryRouter initialEntries={["/apuntar"]}><Routes><Route path="/apuntar" element={<Apuntar />} /><Route path="/analizar" element={<Analizar />} /></Routes></MemoryRouter>);

  it("explica_antes_de_pedir_permiso_y_apaga_la_camara_al_salir", async () => {
    const { unmount } = abrir();
    expect(screen.getByText("Voy a usar tu cámara, tu brújula y tu ubicación. El video no sale de tu celular.")).toBeTruthy();
    expect(navigator.mediaDevices.getUserMedia).not.toHaveBeenCalled();
    await empezar();
    await waitFor(() => expect(screen.getByRole("button", { name: "Tomar foto" })).toBeTruthy());
    expect(pistas[0].stop).not.toHaveBeenCalled();
    unmount();
    expect(pistas.every((p) => p.stop.mock.calls.length === 1)).toBe(true);
  });

  it("dice_que_hay_en_el_centro_y_se_ajusta_si_no_coincide", async () => {
    abrir();
    await empezar();
    girar(A_LA_LUNA);
    await waitFor(() => expect(screen.getByRole("heading", { name: "Luna" })).toBeTruthy());
    expect(screen.getByText("El satélite de la Tierra. Está al este, a media altura.")).toBeTruthy();
    expect(screen.getByText("Según tu brújula")).toBeTruthy();
    expect(vi.mocked(fetch).mock.calls.map(([u]) => String(u)).find((u) => u.includes("/cielo"))).toBe("/api/v1/cielo?lat=19.4&lon=-99.4");   // el lugar, redondeado
    expect((await axe.run(screen.getByRole("dialog"), { rules: { "color-contrast": { enabled: false }, region: { enabled: false } } })).violations.map((v) => v.id)).toEqual([]);
    // La brújula se pierde 90°: ya no hay nada en el centro y una flecha guía.
    for (let i = 0; i < 40; i++) girar({ alpha: 187.7, beta: 127.7, gamma: 0 });
    await waitFor(() => expect(screen.getByText(/Gira a la izquierda: ahí está la Luna/)).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: "¿No coincide? Ajustar" }));
    fireEvent.click(screen.getByRole("button", { name: "Luna" }));
    expect(screen.getByText("Ajustado con la Luna")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Luna" })).toBeTruthy();
  });

  it("la_foto_lleva_la_direccion_y_la_hora_de_ese_instante", async () => {
    const enviados: FormData[] = [];
    vi.stubGlobal("fetch", vi.fn(fetchFalso({
      "/api/v1/cielo": CIELO, "/api/v1/catalogo": CATALOGO, "/api/v1/lugares": LUGARES,
      "/api/v1/analisis": (init?: RequestInit) => { enviados.push(init?.body as FormData); return { estado: 200, cuerpo: RESULTADO }; },
    })));
    vi.spyOn(HTMLVideoElement.prototype, "videoWidth", "get").mockReturnValue(1080);
    vi.spyOn(HTMLVideoElement.prototype, "videoHeight", "get").mockReturnValue(1920);
    HTMLCanvasElement.prototype.toBlob = (listo: BlobCallback) => listo(new Blob(["foto"], { type: "image/jpeg" }));
    abrir();
    await empezar();
    girar(A_LA_LUNA);
    await waitFor(() => expect(screen.getByRole("heading", { name: "Luna" })).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: "Tomar foto" }));
    await waitFor(() => expect(enviados.length).toBe(1));
    expect(Number(enviados[0].get("rumbo"))).toBeCloseTo(86.27, 1);   // contra el norte verdadero
    expect(enviados[0].get("altura")).toBe("37.7");
    expect(enviados[0].get("lat")).toBe("19.4");
    expect(enviados[0].get("fecha")).toMatch(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$/);
    expect(screen.getByText("Apuntabas al este (86°), a 38° sobre el horizonte.")).toBeTruthy();
    expect(pistas.every((p) => p.stop.mock.calls.length === 1)).toBe(true);
  });

  it("si_falta_algo_lo_dice_y_ofrece_otra_salida", async () => {
    Object.assign(navigator, {
      mediaDevices: { getUserMedia: vi.fn(async () => { throw new DOMException("no", "NotAllowedError"); }) },
      geolocation: { watchPosition: (_: PositionCallback, falla: PositionErrorCallback) => { falla({} as GeolocationPositionError); return 1; }, clearWatch: () => undefined },
    });
    vi.useFakeTimers({ shouldAdvanceTime: true });
    abrir();
    await empezar();
    expect(screen.getByText("Buscando la brújula…")).toBeTruthy();
    act(() => { vi.advanceTimersByTime(3100); });
    expect(screen.getByText(/No encontré la brújula/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "subir una foto" }).getAttribute("href")).toBe("/analizar");
    vi.useRealTimers();
    // Llega la brújula, pero no hay permiso para el lugar: se elige la ciudad. Sin cámara, el fondo es el mapa del cielo.
    girar(A_LA_LUNA);
    fireEvent.change(await screen.findByLabelText("¿Desde dónde miras?"), { target: { value: "tesh" } });
    await waitFor(() => expect(screen.getByRole("heading", { name: "Luna" })).toBeTruthy());
    expect(screen.getByText("No pude usar la cámara: este es el mapa del cielo.")).toBeTruthy();
    expect(document.querySelector(".apuntar > canvas")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Tomar foto" })).toBeNull();
  });

  it("avisa_si_apunta_cerca_del_sol", async () => {
    vi.stubGlobal("fetch", vi.fn(fetchFalso({ "/api/v1/cielo": { ...CIELO, fase_clave: "dia", sol: { nombre: "Sol", alt: 40, az: 105 } }, "/api/v1/catalogo": CATALOGO, "/api/v1/lugares": LUGARES })));
    abrir();
    await empezar();
    girar(A_LA_LUNA);
    await waitFor(() => expect(screen.getByRole("alert").textContent).toBe("Ahí está el Sol. No lo mires directo."));
  });
});
