import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CurvaLuz } from "../components/CurvaLuz";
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
    vi.stubGlobal("fetch", vi.fn(async (url: string) => ({
      ok: true,
      json: async () => url.includes("/resumen")
        ? { objetos: 10, detecciones: 50, candidatos_pendientes: 2, descartados: 3 }
        : [{ id: 1, oid: "ZTF26aaaaaaa", ra: 1, dec: 2, n_det: 5, prioridad: 0.8, p_real: 0.9, anomalia: 0.4, banderas: ["raro"], clase_broker: "SNIa" }],
    })));
    render(<MemoryRouter><Panel /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("ZTF26aaaaaaa")).toBeTruthy());
    expect(screen.getByText("raro")).toBeTruthy();
  });
});
