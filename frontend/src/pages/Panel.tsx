import { useState } from "react";
import { Link } from "react-router-dom";
import type { Candidato, Observatorio, Plan, Resumen } from "../api";
import { Contador } from "../components/Contador";
import { Titulo } from "../components/ui";
import { VistaRapida } from "../components/VistaRapida";
import { useVivo } from "../components/Vivo";
import { useApi } from "../hooks";
import { T } from "../textos";

const PRIMEROS = 10; // cuántos candidatos se ven antes de «Ver todos»

export default function Panel() {
  const { ultimoCandidato } = useVivo();
  const v = ultimoCandidato?.id ?? 0; // cambia cuando el agente prioriza uno nuevo: se vuelve a pedir la lista
  const r = useApi<Resumen>(`/resumen?v=${v}`);
  const c = useApi<Candidato[]>(`/candidatos?limite=40&v=${v}`);
  const nuevoId = Number(ultimoCandidato?.datos?.id ?? -1);
  const [vista, setVista] = useState<number | null>(null);
  const [todos, setTodos] = useState(false);
  if (r.error || c.error) return <p className="aviso" role="alert">{T.error}</p>;
  const cifras: [string, number | undefined][] = [
    ["objetos", r.datos?.objetos], ["mediciones", r.datos?.detecciones],
    ["por revisar", r.datos?.candidatos_pendientes], ["descartados", r.datos?.descartados],
  ];
  const lista = todos ? c.datos : c.datos?.slice(0, PRIMEROS);
  return (
    <>
      <Titulo titulo="Supernovas por revisar">Alertas reales de ZTF y Rubin; un agente de IA dice cuáles mirar primero.</Titulo>
      <section className="glass cifras" aria-label="Indicadores">
        {cifras.map(([l, n]) => <div key={l}><strong>{n === undefined ? "—" : <Contador valor={n} />}</strong><span>{l}</span></div>)}
      </section>

      <section className="lista" aria-label="Candidatos priorizados">
        {c.datos?.length === 0 && <p className="muted">Todavía no hay candidatos.</p>}
        {lista?.map((x, i) => (
          <div key={x.id} className={`glass fila ${x.id === nuevoId ? "nuevo-aparece" : ""}`}>
            <span className="rank">{String(i + 1).padStart(2, "0")}</span>
            <button className="fila-boton" onClick={() => setVista(x.id)} aria-haspopup="dialog" aria-label={`Vista rápida de ${x.oid}, ${x.clase.es}`}>
              <strong className="mono">{x.oid}</strong>
              <span className="muted"> · <span title={x.clase.que_es}>{x.clase.es}</span>{x.survey ? ` · ${x.survey}` : ""}</span>
              {x.banderas.map((b) => <span key={b} className="chip">{b}</span>)}
              <span className="pista">
                {x.p_real_frase}{x.anomalia != null && x.anomalia >= 0 ? ` · Curva ${x.anomalia_frase.toLowerCase()}` : ""} · {x.observaciones.toLocaleString("es-MX")} obs.
              </span>
            </button>
            <span className="prioridad">
              <span className="pista">Prioridad <strong>{x.prioridad_frase.toLowerCase()}</strong></span>
              <span className="bar" role="presentation"><i style={{ width: `${Math.min(100, x.prioridad * 100)}%` }} /></span>
              <Link to={`/candidato/${x.id}`} className="pista">Ficha →</Link>
            </span>
          </div>
        ))}
        {(c.datos?.length ?? 0) > PRIMEROS && (
          <button className="btn" onClick={() => setTodos(!todos)}>{todos ? "Ver menos" : `Ver los ${c.datos?.length}`}</button>
        )}
      </section>

      <PlanNoche />
      <VistaRapida id={vista} cerrar={() => setVista(null)} />
    </>
  );
}

/** «Plan de esta noche»: a qué hora observar cada candidato desde un observatorio de México (planificador de IA). */
function PlanNoche() {
  const obs = useApi<Observatorio[]>("/observatorios");
  const [sel, setSel] = useState<number | null>(null);
  const id = sel ?? obs.datos?.[0]?.id ?? null;
  const p = useApi<Plan>(id ? `/plan/${id}` : null);
  const d = p.datos;
  // La barra va del final del crepúsculo (Sol 18° bajo el horizonte) al amanecer; cada bloque es una observación.
  const ini = d?.inicio_noche ? new Date(d.inicio_noche).getTime() : 0;
  const fin = d?.fin_noche ? new Date(d.fin_noche).getTime() : 1;
  const pos = (iso: string) => ((new Date(iso).getTime() - ini) / (fin - ini)) * 100;
  const hora = (t: number) => new Date(t).toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: d?.zona });
  return (
    <section className="glass card" aria-labelledby="plan-titulo">
      <div className="cabecera">
        <h2 id="plan-titulo">Plan de esta noche</h2>
        <select aria-label="Observatorio" value={id ?? ""} onChange={(e) => setSel(Number(e.target.value))}>
          {obs.datos?.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
        </select>
      </div>
      {p.error && <p className="aviso" role="alert">{T.error}</p>}
      {d?.inicio_noche && (
        <>
          <div className="noche" role="img" aria-label="Línea de tiempo de la noche: cada bloque es una observación de 20 minutos">
            {d.items.map((i) => <span key={i.candidato_id} className="bloque" title={`${i.oid} ${i.inicio_local}–${i.fin_local}`} style={{ left: `${pos(i.inicio_utc)}%`, width: `${pos(i.fin_utc) - pos(i.inicio_utc)}%` }} />)}
          </div>
          <div className="noche-eje"><span>{hora(ini)} oscurece</span><span>{hora(fin)} amanece</span></div>
        </>
      )}
      {d && (d.items.length === 0 ? <p className="muted">Ningún candidato cumple las restricciones esta noche.</p> : (
        <ol className="horarios">
          {d.items.map((i) => (
            <li key={i.candidato_id}>
              <span className="mono">{i.inicio_local}–{i.fin_local}</span>
              <span><Link to={`/candidato/${i.candidato_id}`} className="mono">{i.oid}</Link><span className="muted"> · {i.clase} · {i.altitud_deg.toFixed(0)}° de altura</span></span>
            </li>
          ))}
        </ol>
      ))}
    </section>
  );
}
