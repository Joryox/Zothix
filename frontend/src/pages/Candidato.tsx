import { Link, useParams } from "react-router-dom";
import type { Detalle } from "../api";
import { CurvaLuz } from "../components/CurvaLuz";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function Candidato() {
  const { id } = useParams();
  const { datos: d, error } = useApi<Detalle>(`/candidatos/${id}`);
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  if (!d) return <p className="muted">{T.cargando}</p>;
  const tipos: [string, string][] = [["science", T.detalle.ciencia], ["template", T.detalle.plantilla], ["difference", T.detalle.diferencia]];
  return (
    <>
      <p><Link to="/">← {T.detalle.volver}</Link></p>
      <h1 className="mono" style={{ fontSize: "clamp(1.6rem,3.6vw,2.4rem)" }}>{d.oid}</h1>
      <p className="muted">RA {d.ra.toFixed(4)}° · Dec {d.dec.toFixed(4)}° · {d.n_det} detecciones · prioridad {d.prioridad.toFixed(2)}</p>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,440px),1fr))" }}>
        <section className="glass card">
          <h2>{T.detalle.recortes}</h2>
          <div className="stamps">
            {tipos.map(([k, n]) => (
              <figure className="glass stamp" key={k} style={{ margin: 0 }}>
                <img src={`/api/v1/objetos/${d.oid}/recorte/${k}.png`} alt={`${n} de ${d.oid}`} loading="lazy" />
                <figcaption className="muted" style={{ fontSize: ".8rem", marginTop: 6 }}>{n}</figcaption>
              </figure>
            ))}
          </div>
        </section>
        <section className="glass card"><h2>{T.detalle.curva}</h2><CurvaLuz datos={d.curva} /></section>
        <section className="glass card">
          <h2>{T.detalle.razon}</h2>
          <ol className="trace">{d.razonamiento.traza.map((t, i) => <li key={i}>{t}</li>)}</ol>
        </section>
        <section className="glass card">
          <h2>{T.detalle.modelos}</h2>
          <table><thead><tr><th>Modelo</th><th>Salida</th><th>Puntaje</th></tr></thead>
            <tbody>{d.modelos.map((m) => <tr key={m.modelo}><td>{m.modelo}</td><td>{m.etiqueta ?? "—"}</td><td>{m.puntaje.toFixed(2)}</td></tr>)}</tbody></table>
          <h2 style={{ marginTop: 18 }}>{T.detalle.broker}</h2>
          <table><tbody>{d.broker.map((b, i) => <tr key={i}><td>{b.clasificador}</td><td>{b.clase}</td><td>{b.probabilidad.toFixed(2)}</td></tr>)}</tbody></table>
        </section>
      </div>
      <p className="aviso" style={{ marginTop: 20 }}>{T.detalle.aviso}</p>
    </>
  );
}
