import { Link } from "react-router-dom";
import type { Candidato, Resumen } from "../api";
import { Cielo } from "../components/Cielo";
import { Contador } from "../components/Contador";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function Panel() {
  const r = useApi<Resumen>("/resumen");
  const c = useApi<Candidato[]>("/candidatos?limite=40");
  if (r.error || c.error) return <p className="aviso" role="alert">{T.error}</p>;
  const kpis: [string, number | undefined][] = [
    [T.panel.objetos, r.datos?.objetos], [T.panel.detecciones, r.datos?.detecciones],
    [T.panel.candidatos, r.datos?.candidatos_pendientes], [T.panel.descartados, r.datos?.descartados],
  ];
  return (
    <>
      <section className="glass hero">
        <Cielo />
        <h1>{T.panel.titulo}</h1>
        <p className="muted" style={{ maxWidth: 640 }}>{T.panel.sub}</p>
      </section>
      <section className="grid kpis" aria-label="Indicadores">
        {kpis.map(([l, v]) => (
          <div className="glass kpi" key={l}><div className="v">{v === undefined ? "—" : <Contador valor={v} />}</div><div className="l">{l}</div></div>
        ))}
      </section>
      <h2 style={{ margin: "32px 4px 14px" }}>{T.panel.lista}</h2>
      <div className="list">
        {c.datos?.length === 0 && <p className="muted">{T.panel.vacio}</p>}
        {c.datos?.map((x, i) => (
          <Link key={x.id} to={`/candidato/${x.id}`} className="glass row">
            <span className="rank">{String(i + 1).padStart(2, "0")}</span>
            <span>
              <strong className="mono">{x.oid}</strong>{" "}
              {x.banderas.map((b) => <span key={b} className={`chip ${b}`}>{b}</span>)}
              {x.clase_broker && <span className="chip">{x.clase_broker}</span>}
              <div className="muted" style={{ fontSize: ".82rem" }}>
                {T.panel.preal} {(x.p_real * 100).toFixed(0)} % · {T.panel.anomalia} {x.anomalia === null ? "sin curva" : x.anomalia.toFixed(2)} · {x.n_det} det.
              </div>
            </span>
            <span style={{ minWidth: 110 }}>
              <div className="muted" style={{ fontSize: ".75rem" }}>{T.panel.prioridad} {x.prioridad.toFixed(2)}</div>
              <div className="bar" role="presentation"><i style={{ width: `${Math.min(100, x.prioridad * 100)}%` }} /></div>
            </span>
          </Link>
        ))}
      </div>
    </>
  );
}
