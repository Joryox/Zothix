import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { EstadoLocal, LeyendaCielo } from "../components/EstadoLocal";
import { reproduciendo, type Evento } from "../components/Vivo";

afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

const ev = (id: number, tipo: string, hace_s: number): Evento =>
  ({ id, tipo, mensaje: tipo, datos: {}, cuando: new Date(Date.now() - hace_s * 1000).toISOString() });

describe("autosuficiencia (spec 03)", () => {
  it("avisa_cuando_funciona_con_datos_locales", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, json: async () => ({ modo: "datos locales", ultima_ingesta: "2026-11-24T06:01:55+00:00" }) })));
    render(<EstadoLocal />);
    await waitFor(() => expect(screen.getByRole("status").textContent).toContain("Funcionando con datos locales · última ingesta"));
  });

  it("en_linea_o_sin_ruta_no_muestra_nada", async () => {
    const f = vi.fn(async () => ({ ok: false, status: 404, json: async () => ({}) }));
    vi.stubGlobal("fetch", f);
    const { container } = render(<EstadoLocal />);
    await waitFor(() => expect(f).toHaveBeenCalled());
    expect(container.textContent).toBe("");
  });

  it("dice_cuando_la_imagen_es_el_recorte_y_cuando_hay_replica", () => {
    render(<p><LeyendaCielo fuente="recorte" enlinea="Cielo DSS2" /></p>);
    expect(screen.getByText("Recorte del telescopio (sin conexión con SkyView)")).toBeTruthy();
    expect(reproduciendo([ev(3, "repeticion", 10), ev(2, "ingesta_inicio", 900)], Date.now())).toBe(true);
    expect(reproduciendo([ev(3, "objeto_nuevo", 5), ev(2, "repeticion", 60)], Date.now())).toBe(false);
    expect(reproduciendo([ev(3, "repeticion", 900)], Date.now())).toBe(false);
  });
});
