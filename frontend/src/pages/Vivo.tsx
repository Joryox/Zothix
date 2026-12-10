import { useEffect, useState } from "react";
import { enviar, obtener } from "../api";
import { Contador } from "../components/Contador";
import { Explica } from "../components/Termino";
import { Medidor, Titulo } from "../components/ui";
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
      <Titulo titulo="En vivo">Lo que SothiX hace en este momento, según su bitácora real en Oracle.{" "}
        <span className={`estado-vivo ${conectado ? "on" : ""}`}>{conectado ? "● Conectado" : new URLSearchParams(window.location.search).has("captura") ? "(transmisión pausada para la captura)" : "○ Sin conexión en vivo"}</span>
      </Titulo>
      {fallo && <p className="aviso" role="alert">La API no responde: no hay datos en vivo.</p>}
      {sinAlerce && <p className="aviso" role="status"><span aria-hidden="true">⟲ </span>Sin conexión con ALeRCE: se reproducen alertas guardadas (no son nuevas).</p>}
      {m && (
        <>
          <section className="glass cifras" aria-label="Métricas en vivo">
            <div><strong><Contador valor={m.peticiones_minuto} /></strong><span>peticiones a ALeRCE por minuto <Explica titulo="Límite de consultas"><p>{m.limite_explicacion}</p></Explica></span></div>
            <div><strong><Contador valor={m.esperas_10min} /></strong><span>esperas por error 429 (10 min)</span></div>
            <div><strong><Contador valor={m.objetos_nuevos_10min} /></strong><span>objetos nuevos (10 min)</span></div>
            <div><strong>{m.ms_por_inferencia ?? "—"} ms</strong><span>por inferencia</span></div>
          </section>
          <div className="grid dos">
            <section className="glass card">
              <h2>Ingerir más ahora</h2>
              <p className="pista">Hasta 6 objetos recientes de ALeRCE; los modelos los analizan y el agente los prioriza. Una vez por minuto.</p>
              <div className="fila-botones">
                <button className="btn primary" onClick={() => ingerir("ztf")} disabled={m.ingesta.activa}>{m.ingesta.activa ? "Ingiriendo…" : "Ingerir de ZTF"}</button>
                <button className="btn" onClick={() => ingerir("rubin")} disabled={m.ingesta.activa}>{m.ingesta.activa ? "Ingiriendo…" : "Ingerir de Rubin"}</button>
              </div>
              {msg && <p className="pista" role="status">{msg}</p>}
              {(m.ingesta.activa || m.ingesta.fin) && (
                <div>
                  <div className="pista">{m.ingesta.survey ? `${m.ingesta.survey} · ` : ""}{m.ingesta.fase} · {m.ingesta.hechos} de {m.ingesta.total} · {m.ingesta.nuevos} nuevos</div>
                  <Medidor valor={m.ingesta.total ? m.ingesta.hechos / m.ingesta.total : 0} etiqueta="Avance de la ingesta" />
                </div>
              )}
              {m.ingesta.error && <p className="aviso">La última ingesta falló: {m.ingesta.error}</p>}
              {m.errores_10min.length > 0 && <p className="aviso">Errores recientes: {m.errores_10min.join(" · ")}</p>}
            </section>
            <section className="glass card">
              <h2>Filas en la base (Oracle)</h2>
              <table><tbody>{Object.entries(m.filas).map(([t, n]) => <tr key={t}><td>{NOMBRE_TABLA[t] ?? t}</td><td className="mono derecha"><Contador valor={n} /></td></tr>)}</tbody></table>
            </section>
          </div>
        </>
      )}
      <section className="glass card">
        <div className="cabecera"><h2>Bitácora</h2><span className="pista">{eventos.length} eventos</span></div>
        <ol className="bitacora" aria-live="off">
          {eventos.length === 0 && <li className="pista">Aún no llegan eventos. Pulsa «Ingerir de ZTF» o «Ingerir de Rubin» para ver al sistema trabajar.</li>}
          {eventos.slice(0, 80).map((e) => (
            <li key={e.id} className={`ev ${e.tipo}`}><span className="mono pista">{new Date(e.cuando).toLocaleTimeString("es-MX", { hour12: false })}</span> <span aria-hidden="true">{ICONO[e.tipo] ?? "•"}</span> {e.mensaje}</li>
          ))}
        </ol>
      </section>
    </>
  );
}
