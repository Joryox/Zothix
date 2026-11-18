import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { enviar } from "../api";
import { Materia, Tecnico } from "../components/ui";

interface Resp { conversacion: string; respuesta: string; intencion: string; confianza: number; fuentes: { tipo: string; detalle: string }[];
  elementos: { id: number; oid: string; clase: string; prioridad: number; hora?: string }[]; traza: string[]; sugerencias: string[] }
interface Turno { pregunta: string; r?: Resp; error?: string }
const INICIALES = ["¿Qué miro esta noche desde Cananea?", "Enséñame los más urgentes", "¿Por qué es raro el primero de la lista?", "Explícame qué es una supernova", "¿Dónde está la inteligencia artificial?", "¿Qué tan buena es la red neuronal?"];

export default function Preguntale() {
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [texto, setTexto] = useState("");
  const [conv, setConv] = useState<string | null>(null);
  const [esperando, setEsperando] = useState(false);
  const fin = useRef<HTMLDivElement>(null);
  useEffect(() => { fin.current?.scrollIntoView?.({ block: "nearest" }); }, [turnos.length]);
  // En las capturas para la documentación se muestra una pregunta real de ejemplo.
  useEffect(() => { if (new URLSearchParams(window.location.search).has("captura")) preguntar(INICIALES[0]); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const preguntar = async (q: string) => {
    if (!q.trim() || esperando) return;
    setTexto(""); setEsperando(true);
    setTurnos((t) => [...t, { pregunta: q }]);
    try {
      const r = await enviar<Resp>("/preguntar", { pregunta: q, conversacion: conv ?? undefined });
      setConv(r.conversacion);
      setTurnos((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, r } : x)));
    } catch (e) { setTurnos((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, error: (e as Error).message } : x))); }
    setEsperando(false);
  };
  return (
    <>
      <div className="cabecera"><h1 style={{ margin: 0 }}>Pregúntale a SothiX</h1><Materia m="IA" /></div>
      <p className="muted" style={{ maxWidth: 760 }}>Responde solo con lo que hay en su base de datos y en sus modelos, cita de dónde sale cada dato y dice «no lo sé» cuando no sabe. No usa ningún modelo de lenguaje ni servicio externo: clasifica tu pregunta con Bayes ingenuo y reglas, y cada respuesta guarda por qué la dio.</p>
      <section className="glass card chat" aria-label="Conversación">
        {turnos.length === 0 && <p className="pista">Escribe una pregunta o elige una sugerencia.</p>}
        {turnos.map((t, i) => (
          <div key={i} className="turno">
            <p className="burbuja yo"><span className="sr-only">Tú: </span>{t.pregunta}</p>
            {t.error && <p className="aviso">No pude responder: {t.error}</p>}
            {t.r && (
              <div className="burbuja sothix" aria-live="polite">
                <span className="sr-only">SothiX: </span>
                <p style={{ margin: 0 }}>{t.r.respuesta}</p>
                {t.r.elementos.length > 0 && <ul>{t.r.elementos.map((e) => <li key={e.id}>{e.hora ? `${e.hora} · ` : ""}<Link to={`/candidato/${e.id}`} className="mono">{e.oid}</Link> · {e.clase}</li>)}</ul>}
                {t.r.fuentes.length > 0 && <p className="pista">De dónde sale: {t.r.fuentes.map((f) => `${f.tipo} (${f.detalle})`).join(" · ")}</p>}
                <Tecnico titulo="Ver por qué respondió así">
                  <p className="pista">Intención: {t.r.intencion} · confianza {(t.r.confianza * 100).toFixed(0)} %</p>
                  <ol className="trace">{t.r.traza.map((x, k) => <li key={k}>{x}</li>)}</ol>
                </Tecnico>
              </div>
            )}
            {!t.r && !t.error && <p className="pista">SothiX está pensando…</p>}
          </div>
        ))}
        <div ref={fin} />
      </section>
      <div className="sugerencias">{INICIALES.map((s) => <button key={s} className="chip boton-chip" onClick={() => preguntar(s)}>{s}</button>)}</div>
      <form className="caja-pregunta" onSubmit={(e) => { e.preventDefault(); preguntar(texto); }}>
        <label className="sr-only" htmlFor="pregunta">Tu pregunta</label>
        <input id="pregunta" type="text" maxLength={500} value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Escribe tu pregunta…" autoComplete="off" />
        <button className="btn primary" disabled={esperando || !texto.trim()}>Preguntar</button>
      </form>
    </>
  );
}
