import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Bienvenida } from "../components/Bienvenida";
import { CurvaLuz } from "../components/CurvaLuz";
import { Materia, Tecnico } from "../components/ui";
import Panel from "../pages/Panel";

afterEach(() => vi.restoreAllMocks());

describe("interfaz", () => {
  it("dibuja_la_curva_de_luz", () => {
    const datos = [0, 1, 2, 3].map((i) => ({ mjd: 61000 + i, mag: 18 + i * 0.1, err: 0.05, banda: "g" }));
    const { container } = render(<CurvaLuz datos={datos} />);
    expect(container.querySelectorAll("circle").length).toBe(4);
    expect(screen.getByRole("img").getAttribute("aria-label")).toContain("Curva de luz");
  });

  it("muestra_los_candidatos_del_panel", async () => {
    // El panel pide el resumen, los candidatos y, para «Plan de esta noche», los observatorios y el plan del primero.
    const RESUMEN = { objetos: 10, detecciones: 50, candidatos_pendientes: 2, descartados: 3, revisados: 0 };
    const CANDIDATOS = [{ id: 1, oid: "ZTF26aaaaaaa", ra: 1, dec: 2, observaciones: 5, prioridad: 0.8, prioridad_frase: "Alta", p_real: 0.97,
      p_real_frase: "Casi seguro que es real", anomalia: 0.9, anomalia_frase: "Muy inusual", banderas: ["raro"],
      clase: { codigo: "SNIa", es: "Supernova tipo Ia", que_es: "Explosión de una enana blanca." }, resumen: "", estado: "pendiente" }];
    const OBSERVATORIOS = [{ id: 1, nombre: "San Pedro Mártir", zona: "America/Tijuana" }];
    const PLAN = { noche: "2026-12-10", observatorio: "San Pedro Mártir", zona: "America/Tijuana", explicacion: "", parametros: {},
      inicio_noche: "2026-12-11T02:00:00Z", fin_noche: "2026-12-11T12:00:00Z",
      items: [{ candidato_id: 1, oid: "ZTF26aaaaaaa", inicio_utc: "2026-12-11T02:00:00Z", fin_utc: "2026-12-11T02:20:00Z",
        inicio_local: "18:00", fin_local: "18:20", altitud_deg: 40, sep_luna_deg: 90, prioridad: 0.8, clase: "Supernova tipo Ia" }] };
    vi.stubGlobal("fetch", vi.fn(async (url: string) => ({
      ok: true,
      json: async () => url.includes("/resumen") ? RESUMEN : url.includes("/observatorios") ? OBSERVATORIOS
        : url.includes("/plan/1") ? PLAN : CANDIDATOS,
    })));
    render(<MemoryRouter><Panel /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("ZTF26aaaaaaa")).toBeTruthy());
    expect(screen.getByText("Supernova tipo Ia")).toBeTruthy();
    expect(screen.getByText(/Casi seguro que es real/)).toBeTruthy();
    await waitFor(() => expect(screen.getByText("18:00–18:20")).toBeTruthy());  // el horario del plan de esta noche
  });

  it("la_bienvenida_se_puede_saltar", () => {
    const cerrar = vi.fn();
    render(<Bienvenida abierta cerrar={cerrar} />);
    expect(screen.getByText("Toma una foto del cielo")).toBeTruthy();
    fireEvent.click(screen.getByText("Siguiente"));
    expect(screen.getByText("SothiX te responde")).toBeTruthy();
    fireEvent.click(screen.getByText("Saltar"));
    expect(cerrar).toHaveBeenCalled();
  });

  it("marca_la_materia_y_pliega_lo_tecnico", () => {
    render(<div><Materia m="IA" /><Materia m="VCML" /><Tecnico><p>fórmula</p></Tecnico></div>);
    expect(screen.getByText("Inteligencia artificial")).toBeTruthy();
    expect(screen.getByText("Visión y ML")).toBeTruthy();
    expect(screen.getByText("Ver detalle técnico").closest("details")?.hasAttribute("open")).toBe(false);
  });
});
