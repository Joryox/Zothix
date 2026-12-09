import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { enviar, type Detalle } from "../api";
import { CurvaLuz } from "../components/CurvaLuz";
import { SonidoCurva } from "../components/Sonido";
import { useSesion } from "../components/Sesion";
import { Cabecera, ComoLeer, Materia, Tecnico } from "../components/ui";
import { useApi } from "../hooks";
import { T } from "../textos";

const ORDEN = ["science", "template", "difference"] as const;

export default function Candidato() {
  const { id } = useParams();
  const [n, setN] = useState(0);
  const { datos: d, error } = useApi<Detalle>(`/candidatos/${id}?v=${n}`);
  const { usuario, abrir } = useSesion();
  const [msg, setMsg] = useState("");
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  if (!d) return <p className="muted">{T.cargando}</p>;
  const marcar = async (estado: string) => {
    try { await enviar(`/candidatos/${d.id}/revision`, { estado }); setMsg(`Marcado como «${estado}».`); setN(n + 1); }
    catch (e) { setMsg((e as Error).message); }
  };
  return (
    <>
      <p><Link to="/panel">← {T.detalle.volver}</Link></p>
      <h1 className="mono" style={{ fontSize: "clamp(1.6rem,3.6vw,2.4rem)", marginBottom: 6 }}>{d.oid}</h1>
      <p className="muted" style={{ marginBottom: 6 }}>
        {d.survey && <span className="chip survey">{d.survey}</span>} <span className="chip" title={d.clase.que_es}>{d.clase.es}</span> {d.clase.que_es}
      </p>
      <p className="pista">Nombre: {d.survey === "Rubin"
        ? `el Observatorio Rubin lo detectó por primera vez en ${d.anio_deteccion}; el número es su identificador único. `
        : `${d.anio_deteccion ? `el telescopio ZTF lo detectó por primera vez en ${d.anio_deteccion}; ` : ""}las letras son su código único. `}
        Posición en el cielo: ascensión recta {d.ra.toFixed(3)}°, declinación {d.dec.toFixed(3)}°.</p>
      {d.nota_survey && <p className="pista">{d.nota_survey}</p>}

      {["AGN", "QSO", "Blazar"].includes(d.clase.codigo ?? "") && (
        <Link to="/galeria" className="glass card enlace-galeria" style={{ textDecoration: "none", color: "inherit", margin: "12px 0" }}>
          <img src="/galeria/eso1907a.jpg" alt="" />
          <span><strong>En el centro de este objeto hay un agujero negro supermasivo tragando gas.</strong><br /><span className="pista">Ver imágenes reales de agujeros negros (Event Horizon Telescope) →</span></span>
        </Link>
      )}
      <section className="glass card" style={{ margin: "16px 0" }}>
        <Cabecera titulo="En pocas palabras" materia="IA" />
        <p style={{ fontSize: "1.05rem" }}>{d.resumen}</p>
        <ul className="frases">{d.razonamiento.frases.map((f, i) => <li key={i}>{f}</li>)}</ul>
        <Tecnico>
          <p className="pista">Así lo calculó el agente (reglas de producción, teorema de Bayes y lógica difusa):</p>
          <ol className="trace">{d.razonamiento.traza.map((t, i) => <li key={i}>{t}</li>)}</ol>
        </Tecnico>
      </section>

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,440px),1fr))" }}>
        <section className="glass card">
          <Cabecera titulo="Las fotos de la alerta" materia="VCML" />
          <div className="stamps">
            {ORDEN.map((k) => (
              <figure className="glass stamp" key={k} style={{ margin: 0 }}>
                <img src={`/api/v1/objetos/${d.oid}/recorte/${k}.png`} alt={`${d.recortes[k].nombre} de ${d.oid}`} loading="lazy" />
                <figcaption style={{ fontSize: ".85rem", marginTop: 6 }}><strong>{d.recortes[k].nombre}</strong><div className="pista">{d.recortes[k].detalle}</div></figcaption>
              </figure>
            ))}
            <figure className="glass stamp" style={{ margin: 0 }}>
              <img src={`/api/v1/objetos/${d.oid}/gradcam.png`} alt={`Zona donde se fijó la red neuronal en ${d.oid}`} loading="lazy" />
              <figcaption style={{ fontSize: ".85rem", marginTop: 6 }}><strong>Dónde miró la red</strong><div className="pista">Grad-CAM: lo más claro es lo que más pesó en su decisión.</div></figcaption>
            </figure>
          </div>
          <ComoLeer titulo="Qué significan estas fotos">
            La primera es la foto de esa noche; la segunda, la misma zona fotografiada antes; la tercera es la resta de ambas: si queda un punto brillante en el centro, algo cambió ahí. Con esas tres imágenes la red neuronal decidió: <strong>{d.p_real_frase.toLowerCase()}</strong> ({(d.p_real * 100).toFixed(0)} %).
          </ComoLeer>
        </section>
        <section className="glass card">
          <Cabecera titulo="Curva de luz" materia="VCML" />
          <CurvaLuz datos={d.curva} />
          <SonidoCurva datos={d.curva} />
          <ComoLeer titulo="Cómo leer esta gráfica">
            <ul>
              <li>Cada punto es una medición del brillo en una noche; el eje horizontal es el tiempo en días.</li>
              <li>En astronomía, <strong>un número de magnitud menor significa más brillante</strong>: por eso arriba está lo más brillante.</li>
              <li>Los colores son los filtros de la cámara: verde (g), rojo (r) e infrarrojo cercano (i).</li>
              {d.curva_descripcion ? d.curva_descripcion.map((f, i) => <li key={i}><strong>En este objeto:</strong> {f}</li>) : <li>Este objeto tiene pocas mediciones para describir un patrón.</li>}
            </ul>
          </ComoLeer>
        </section>
        <section className="glass card">
          <Cabecera titulo="Qué dice cada modelo" />
          <table><thead><tr><th>Modelo</th><th>Materia</th><th>Respuesta</th></tr></thead>
            <tbody>{d.modelos.map((m) => (
              <tr key={m.codigo}><td>{m.modelo}</td><td><Materia m={m.materia} /></td>
                <td>{m.codigo.startsWith("anomalias") ? `Rareza ${m.puntaje.toFixed(2)} de 1 (${d.anomalia_frase.toLowerCase()})` : `${m.salida ?? "—"} (${(m.puntaje * 100).toFixed(0)} %)`}</td></tr>
            ))}</tbody></table>
          <h3 style={{ marginTop: 18 }}>Lo que dice ALeRCE</h3>
          <p>{d.broker_resumen ?? "Sin clasificación del broker."}</p>
          <Tecnico titulo={`Ver las ${d.broker.length} clasificaciones del broker`}>
            <table><tbody>{d.broker.map((b, i) => <tr key={i}><td>{b.clasificador}</td><td>{b.clase}</td><td>{(b.probabilidad * 100).toFixed(0)} %</td></tr>)}</tbody></table>
          </Tecnico>
        </section>
        <section className="glass card">
          <Cabecera titulo="Revisión humana" />
          <p className="pista">Estado actual: <strong>{d.estado}</strong>. Solo una persona puede marcarlo como revisado.</p>
          {usuario ? (
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <button className="btn primary" onClick={() => marcar("revisado")}>Marcar como revisado</button>
              <button className="btn" onClick={() => marcar("descartado")}>Descartar</button>
              <button className="btn" onClick={() => marcar("pendiente")}>Volver a pendiente</button>
            </div>
          ) : <button className="btn" onClick={abrir}>Inicia sesión para marcarlo</button>}
          {msg && <p role="status" className="pista">{msg}</p>}
          {d.revisiones.length > 0 && <ul className="frases" style={{ marginTop: 12 }}>{d.revisiones.map((r, i) => <li key={i}>{r.por} lo marcó como «{r.estado}» el {new Date(r.cuando).toLocaleString("es-MX")}{r.comentario ? `: ${r.comentario}` : ""}</li>)}</ul>}
          <p className="aviso" style={{ marginTop: 14 }}>{d.aviso}</p>
        </section>
      </div>
    </>
  );
}
