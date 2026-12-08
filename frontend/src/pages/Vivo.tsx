import { useEffect, useState } from "react";
import { enviar, obtener } from "../api";
import { Contador } from "../components/Contador";
import { Explica } from "../components/Termino";
import { ComoLeer, Materia, Medidor } from "../components/ui";
import { useVivo } from "../components/Vivo";

interface M {
  peticiones_minuto: number; latencia_ms: number | null; limite_propio_minuto: number; limite_explicacion: string;
  esperas_10min: number; segundos_espera_10min: number; errores_10min: string[]; inferencias_segundo: number;
  ms_por_inferencia: number | null; filas: Record<string, number>; objetos_nuevos_10min: number;
  ultima_peticion: { cuando: string; estado: number } | null; modelo_vision: string | null;
  ingesta: { activa: boolean; fase: string; total: number; hechos: number; nuevos: number; error: string | null; fin: string | null; survey?: string | null };
}
const NOMBRE_TABLA: Record<string, string> = { astro_object: "Objetos", detection: "Detecciones", stamp: "Imágenes", prediction: "Predicciones", candidate: "Candidatos", human_review: "Revisiones humanas", system_event: "Eventos en la bitácora" };
const ICONO: Record<string, string> = { peticion: "↗", espera: "⏸", objeto_nuevo: "✦", inferencia: "◉", candidato_nuevo: "★", ingesta_inicio: "▶", ingesta_fin: "■", error: "⚠", aviso: "ℹ", repeticion: "⟲" };

export default function Vivo() {
  const { conectado, eventos, sinAlerce } = useVivo();
  const [m, setM] = useState<M | null>(null);
  const [msg, setMsg] = useState("");
  const [fallo, setFallo] = useState(false);
  useEffect(() => {
    let vivo = true;
    const leer = () => obtener<M>("/vivo").then((d) => { if (vivo) { setM(d); setFallo(false); } }).catch(() => vivo && setFallo(true));
    leer();
    const t = setInterval(leer, m?.ingesta.activa ? 1500 : 4000);
    return () => { vivo = false; clearInterval(t); };
  }, [m?.ingesta.activa]);
  const ingerir = async (survey: "ztf" | "rubin") => {
    setMsg("");
    try { const r = await enviar<{ mensaje: string }>(`/vivo/ingerir?n=6&survey=${survey}`); setMsg(r.mensaje); } catch (e) { setMsg((e as Error).message); }
  };
  return (
    <>
      <div className="cabecera"><h1 style={{ margin: 0 }}>Centro de control en vivo</h1><span className={`estado-vivo ${conectado ? "on" : ""}`}>{conectado ? "● Conectado a la bitácora" : new URLSearchParams(window.location.search).has("captura") ? "Captura de pantalla: transmisión pausada" : "○ Sin conexión en vivo"}</span></div>
      <p className="muted" style={{ maxWidth: 760 }}>Lo que SothiX consume y hace en este momento. Cada número sale de la bitácora real de eventos en Oracle o de contar filas; si ALeRCE no responde, aquí se ve el error en lugar de movimiento inventado.</p>
      {fallo && <p className="aviso" role="alert">La API no responde: no hay datos en vivo.</p>}
      {sinAlerce && <p className="aviso" role="status"><span aria-hidden="true">⟲ </span>Sin conexión con ALeRCE: se están reproduciendo alertas guardadas en Oracle (no son alertas nuevas). Los modelos sí corren de verdad sobre ellas, pero no se guardan predicciones nuevas.</p>}
      {m && (
        <>
          <section className="grid kpis" aria-label="Métricas en vivo">
            <div className="glass kpi"><div className="v"><Contador valor={m.peticiones_minuto} /></div><div className="l">Peticiones a ALeRCE · último minuto <Explica titulo="Límite de consultas"><p>{m.limite_explicacion}</p></Explica></div>
              <Medidor valor={Math.min(1, m.peticiones_minuto / Math.max(1, m.limite_propio_minuto))} etiqueta="Uso del límite propio" /><div className="pista">Límite propio ≈ {m.limite_propio_minuto}/min · latencia {m.latencia_ms ? `${Math.round(m.latencia_ms)} ms` : "—"}</div></div>
            <div className="glass kpi"><div className="v"><Contador valor={m.esperas_10min} /></div><div className="l">Esperas aplicadas · 10 min</div><div className="pista">{m.segundos_espera_10min} s esperando porque ALeRCE pidió calma (error 429)</div></div>
            <div className="glass kpi"><div className="v"><Contador valor={m.objetos_nuevos_10min} /></div><div className="l">Objetos nuevos · 10 min</div><div className="pista">{m.ultima_peticion ? `Última petición: ${new Date(m.ultima_peticion.cuando).toLocaleTimeString("es-MX")} (HTTP ${m.ultima_peticion.estado})` : "Sin peticiones recientes"}</div></div>
            <div className="glass kpi"><div className="v">{m.ms_por_inferencia ?? "—"}<small style={{ fontSize: ".9rem" }}> ms</small></div><div className="l">Por inferencia <Materia m="VCML" /></div><div className="pista">{m.inferencias_segundo} inferencias/s en el último minuto</div></div>
          </section>
          <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,420px),1fr))", marginTop: 18 }}>
            <section className="glass card">
              <h2>Ingerir más ahora</h2>
              <p className="pista">Pide a ALeRCE hasta 6 objetos recientes que aún no estén en la base, los analiza con la red neuronal (y, en ZTF, con el clasificador de curvas y el detector de rarezas) y el agente decide su prioridad. Máximo una ingesta por minuto. Si ALeRCE no responde, en vez de esperar reproduce alertas ya guardadas (⟲).</p>
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <button className="btn primary" onClick={() => ingerir("ztf")} disabled={m.ingesta.activa}>{m.ingesta.activa ? "Ingiriendo…" : "Ingerir de ZTF"}</button>
                <button className="btn" onClick={() => ingerir("rubin")} disabled={m.ingesta.activa}>{m.ingesta.activa ? "Ingiriendo…" : "Ingerir de Rubin"}</button>
              </div>
              {msg && <p className="pista" role="status">{msg}</p>}
              {(m.ingesta.activa || m.ingesta.fin) && (
                <div style={{ marginTop: 12 }}>
                  <div className="pista">{m.ingesta.survey ? `${m.ingesta.survey} · ` : ""}{m.ingesta.fase} · {m.ingesta.hechos} de {m.ingesta.total} · {m.ingesta.nuevos} nuevos</div>
                  <Medidor valor={m.ingesta.total ? m.ingesta.hechos / m.ingesta.total : 0} etiqueta="Avance de la ingesta" />
                </div>
              )}
              {m.ingesta.error && <p className="aviso">La última ingesta falló: {m.ingesta.error}</p>}
              {m.errores_10min.length > 0 && <p className="aviso">Errores recientes: {m.errores_10min.join(" · ")}</p>}
            </section>
            <section className="glass card">
              <h2>Filas en la base (Oracle)</h2>
              <table><tbody>{Object.entries(m.filas).map(([t, n]) => <tr key={t}><td>{NOMBRE_TABLA[t] ?? t}</td><td className="mono" style={{ textAlign: "right" }}><Contador valor={n} /></td></tr>)}</tbody></table>
            </section>
          </div>
        </>
      )}
      <section className="glass card" style={{ marginTop: 18 }}>
        <div className="cabecera"><h2>Bitácora en vivo</h2><span className="pista">{eventos.length} eventos recibidos</span></div>
        <ComoLeer titulo="Qué es esto">Cada línea es un evento real que el servidor anotó y transmitió al momento: peticiones a ALeRCE (↗), esperas (⏸), objetos nuevos (✦), inferencias (◉), decisiones del agente (★) y, sin conexión con ALeRCE, alertas guardadas reproducidas (⟲).</ComoLeer>
        <ol className="bitacora" aria-live="off">
          {eventos.length === 0 && <li className="pista">Aún no llegan eventos. Pulsa «Ingerir de ZTF» o «Ingerir de Rubin» para ver al sistema trabajar.</li>}
          {eventos.slice(0, 80).map((e) => (
            <li key={e.id} className={`ev ${e.tipo}`}><span className="mono pista">{new Date(e.cuando).toLocaleTimeString("es-MX")}</span> <span aria-hidden="true">{ICONO[e.tipo] ?? "•"}</span> {e.mensaje}</li>
          ))}
        </ol>
      </section>
    </>
  );
}
