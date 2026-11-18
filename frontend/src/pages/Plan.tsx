import { useState } from "react";
import { Link } from "react-router-dom";
import type { Observatorio, Plan as PlanT } from "../api";
import { ComoLeer, Materia, Tecnico } from "../components/ui";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function Plan() {
  const obs = useApi<Observatorio[]>("/observatorios");
  const [sel, setSel] = useState<number | null>(null);
  const [n, setN] = useState(0);
  const id = sel ?? obs.datos?.[0]?.id ?? null;
  const p = useApi<PlanT>(id ? `/plan/${id}${n ? `?regenerar=true&v=${n}` : ""}` : null);
  const d = p.datos;
  const ini = d?.inicio_noche ? new Date(d.inicio_noche).getTime() : 0;
  const fin = d?.fin_noche ? new Date(d.fin_noche).getTime() : 1;
  const pos = (iso: string) => ((new Date(iso).getTime() - ini) / (fin - ini)) * 100;
  const hora = (t: number) => new Date(t).toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit", timeZone: d?.zona });
  return (
    <>
      <div className="cabecera"><h1 style={{ margin: 0 }}>{T.plan.titulo}</h1><Materia m="IA" /></div>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center", margin: "16px 0 20px" }}>
        <label className="muted" htmlFor="obs">{T.plan.observatorio}</label>
        <select id="obs" value={id ?? ""} onChange={(e) => { setSel(Number(e.target.value)); setN(0); }}>
          {obs.datos?.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
        </select>
        <button className="btn" onClick={() => setN(n + 1)}>{T.plan.regenerar}</button>
      </div>
      {p.error && <p className="aviso" role="alert">{T.error}</p>}
      {d && (
        <>
          <p style={{ maxWidth: 760 }}>{d.explicacion}</p>
          {d.inicio_noche && (
            <section className="glass card" style={{ marginBottom: 18 }}>
              <h2>La noche, de principio a fin</h2>
              <div className="noche" role="img" aria-label="Línea de tiempo de la noche">
                {d.items.map((i) => <span key={i.candidato_id} className="bloque" title={`${i.oid} ${i.inicio_local}–${i.fin_local}`} style={{ left: `${pos(i.inicio_utc)}%`, width: `${pos(i.fin_utc) - pos(i.inicio_utc)}%` }} />)}
              </div>
              <div className="noche-eje"><span>{hora(ini)} oscurece</span><span>{hora((ini + fin) / 2)}</span><span>{hora(fin)} amanece</span></div>
              <ComoLeer titulo="Cómo leer la línea de tiempo">Cada bloque es una observación de 20 minutos. La barra va del final del crepúsculo (cuando el Sol baja 18° bajo el horizonte) al inicio del amanecer, en hora local del observatorio.</ComoLeer>
            </section>
          )}
          <div className="timeline">
            {d.items.length === 0 && <p className="muted">{T.plan.vacio}</p>}
            {d.items.map((i) => (
              <div className="glass slot" key={i.candidato_id}>
                <strong className="mono">{i.inicio_local}–{i.fin_local}</strong>
                <span><Link to={`/candidato/${i.candidato_id}`} className="mono">{i.oid}</Link> · {i.clase}
                  <span className="muted"> · a {i.altitud_deg.toFixed(0)}° sobre el horizonte · a {i.sep_luna_deg.toFixed(0)}° de la Luna</span></span>
              </div>
            ))}
          </div>
          <Tecnico>
            <p className="pista">Problema de satisfacción de restricciones: altura ≥ {String(d.parametros.altitud_min_deg)}°, separación lunar ≥ {String(d.parametros.separacion_luna_min_deg)}°, Sol ≤ {String(d.parametros.sol_max_deg)}°. Utilidad de la estrategia voraz: {Number(d.parametros.voraz).toFixed(3)}; de la ramificación y acotamiento: {Number(d.parametros.optimo).toFixed(3)}; nodos explorados: {String(d.parametros.nodos)}; óptimo comprobado: {d.parametros.exacto ? "sí" : "no"}.</p>
          </Tecnico>
        </>
      )}
    </>
  );
}
