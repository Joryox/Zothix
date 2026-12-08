import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";

export interface Evento { id: number; tipo: string; mensaje: string; datos: Record<string, unknown>; cuando: string }
interface Ctx { conectado: boolean; eventos: Evento[]; ultimoCandidato: Evento | null; porMinuto: number; sinAlerce: boolean }
const VivoCtx = createContext<Ctx>({ conectado: false, eventos: [], ultimoCandidato: null, porMinuto: 0, sinAlerce: false });

/** Sin ALeRCE, la ingesta reproduce alertas guardadas (eventos «repeticion»). Si el evento de ingesta más
 *  reciente es una repetición de hace menos de 5 minutos, se avisa: lo que se ve NO son alertas nuevas. */
export function reproduciendo(eventos: Evento[], ahora: number): boolean {
  const ult = eventos.find((e) => e.tipo === "repeticion" || e.tipo === "ingesta_inicio" || e.tipo === "objeto_nuevo");
  return !!ult && ult.tipo === "repeticion" && ahora - new Date(ult.cuando).getTime() < 5 * 60000;
}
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
  const sinAlerce = reproduciendo(eventos, ahora);
  return <VivoCtx.Provider value={{ conectado, eventos, ultimoCandidato, porMinuto, sinAlerce }}>{children}</VivoCtx.Provider>;
}
