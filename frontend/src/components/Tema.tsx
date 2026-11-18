import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

type Modo = "dark" | "light";
const Ctx = createContext<{ modo: Modo; alternar: () => void }>({ modo: "dark", alternar: () => {} });
export const useTema = () => useContext(Ctx);

function inicial(): Modo {
  const q = new URLSearchParams(window.location.search).get("tema");
  if (q === "claro") return "light";
  if (q === "oscuro") return "dark";
  try {
    const g = localStorage.getItem("sothix-tema");
    if (g === "dark" || g === "light") return g;
  } catch { /* sin almacenamiento */ }
  return window.matchMedia?.("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

export function ProveedorTema({ children }: { children: ReactNode }) {
  const [modo, setModo] = useState<Modo>(inicial);
  useEffect(() => {
    document.documentElement.dataset.theme = modo;
    try { localStorage.setItem("sothix-tema", modo); } catch { /* ignorar */ }
  }, [modo]);
  return <Ctx.Provider value={{ modo, alternar: () => setModo(modo === "dark" ? "light" : "dark") }}>{children}</Ctx.Provider>;
}

/** Logo que cambia solo con el modo (no se escala más allá de su tamaño original). */
export function Logo({ alto = 38, isotipo = false }: { alto?: number; isotipo?: boolean }) {
  const { modo } = useTema();
  const base = isotipo ? "isotipo" : "logo";
  return <img className="logo" src={`/${base}-${modo === "dark" ? "oscuro" : "dia"}.png`} alt="SothiX" style={{ height: alto }} />;
}
