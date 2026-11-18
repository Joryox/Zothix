import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";

export interface Evento { id: number; tipo: string; mensaje: string; datos: Record<string, unknown>; cuando: string }
interface Ctx { conectado: boolean; eventos: Evento[]; ultimoCandidato: Evento | null; porMinuto: number }
const VivoCtx = createContext<Ctx>({ conectado: false, eventos: [], ultimoCandidato: null, porMinuto: 0 });
export const useVivo = () => useContext(VivoCtx);

/** Escucha la bitácora real del servidor (Server-Sent Events). Si se corta, lo dice; no inventa actividad. */
export function ProveedorVivo({ children }: { children: ReactNode }) {
  const [conectado, setConectado] = useState(false);
  const [eventos, setEventos] = useState<Evento[]>([]);
  const [ultimoCandidato, setUltimo] = useState<Evento | null>(null);
  const [ahora, setAhora] = useState(() => Date.now());
  const fuente = useRef<EventSource | null>(null);
  useEffect(() => {
    fetch("/api/v1/vivo/recientes?n=40").then((r) => (r.ok ? r.json() : [])).then((v: Evento[]) => setEventos((act) => (act.length ? act : v))).catch(() => null);
    if (typeof EventSource === "undefined" || new URLSearchParams(window.location.search).has("captura")) return;
    const es = new EventSource("/api/v1/vivo/eventos");
    fuente.current = es;
    es.onopen = () => setConectado(true);
    es.onerror = () => setConectado(false);
    es.addEventListener("evento", (m) => {
      const e = JSON.parse((m as MessageEvent).data) as Evento;
      setEventos((v) => (v.some((x) => x.id === e.id) ? v : [e, ...v].slice(0, 200)));
      if (e.tipo === "candidato_nuevo") setUltimo(e);
    });
    const t = setInterval(() => setAhora(Date.now()), 5000);
    return () => { es.close(); clearInterval(t); };
  }, []);
  const porMinuto = eventos.filter((e) => ahora - new Date(e.cuando).getTime() < 60000).length;
  return <VivoCtx.Provider value={{ conectado, eventos, ultimoCandidato, porMinuto }}>{children}</VivoCtx.Provider>;
}
