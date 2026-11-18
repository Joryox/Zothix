import { useState } from "react";
import { Link } from "react-router-dom";
import type { Observatorio, Plan as PlanT } from "../api";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function Plan() {
  const obs = useApi<Observatorio[]>("/observatorios");
  const [sel, setSel] = useState<number | null>(null);
  const [n, setN] = useState(0);
  const id = sel ?? obs.datos?.[0]?.id ?? null;
  const p = useApi<PlanT>(id ? `/plan/${id}${n ? "?regenerar=true" : ""}` : null);
  const tz = id === 2 ? "America/Hermosillo" : "America/Tijuana";
  const hora = (iso: string) => new Date(iso).toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit", timeZone: tz });
  return (
    <>
      <h1>{T.plan.titulo}</h1>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center", marginBottom: 20 }}>
        <label className="muted" htmlFor="obs">{T.plan.observatorio}</label>
        <select id="obs" value={id ?? ""} onChange={(e) => { setSel(Number(e.target.value)); setN(0); }}>
          {obs.datos?.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
        </select>
        <button className="btn" onClick={() => setN(n + 1)}>{T.plan.regenerar}</button>
      </div>
      {p.error && <p className="aviso" role="alert">{T.error}</p>}
      {p.datos && (
        <>
          <p className="muted">
            {p.datos.noche} · {T.plan.voraz}: {Number(p.datos.parametros.voraz).toFixed(2)} → {T.plan.optimo}: {Number(p.datos.parametros.optimo).toFixed(2)}
            {" "}({Number(p.datos.parametros.nodos).toLocaleString("es-MX")} nodos{p.datos.parametros.exacto ? ", óptimo comprobado" : ", búsqueda truncada"})
          </p>
          <div className="timeline">
            {p.datos.items.length === 0 && <p className="muted">{T.plan.vacio}</p>}
            {p.datos.items.map((i) => (
              <div className="glass slot" key={i.candidato_id}>
                <strong className="mono">{hora(i.inicio_utc)}–{hora(i.fin_utc)}</strong>
                <span><Link to={`/candidato/${i.candidato_id}`} className="mono">{i.oid}</Link>
                  <span className="muted"> · {T.plan.altura} {i.altitud_deg.toFixed(0)}° · {T.plan.luna} {i.sep_luna_deg.toFixed(0)}°</span></span>
              </div>
            ))}
          </div>
        </>
      )}
    </>
  );
}
