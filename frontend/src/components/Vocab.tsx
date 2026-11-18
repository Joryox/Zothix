import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { obtener, type Vocab } from "../api";

const Ctx = createContext<Vocab | null>(null);
export const useVocab = () => useContext(Ctx);

export function ProveedorVocab({ children }: { children: ReactNode }) {
  const [v, setV] = useState<Vocab | null>(null);
  useEffect(() => { obtener<Vocab>("/vocabulario").then(setV).catch(() => setV(null)); }, []);
  return <Ctx.Provider value={v}>{children}</Ctx.Provider>;
}
