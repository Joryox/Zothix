import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { enviar, type Detalle } from "../api";
import { CurvaLuz } from "../components/CurvaLuz";
import { useSesion } from "../components/Sesion";
import { SonidoCurva } from "../components/Sonido";
import { Cabecera, Materia, Tecnico } from "../components/ui";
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
      <header className="titulo">
        <Link to="/panel" className="pista">← Supernovas</Link>
        <h1 className="mono">{d.oid}</h1>
        <p className="muted"><span title={d.clase.que_es}>{d.clase.es}</span>{d.survey ? ` · ${d.survey}` : ""} · {d.clase.que_es}</p>
      </header>

      <section className="glass card">
        <Cabecera titulo="En pocas palabras" materia="IA" />
        <p>{d.resumen}</p>
        <ul className="frases">{d.razonamiento.frases.map((f, i) => <li key={i}>{f}</li>)}</ul>
        <Tecnico>
          <p className="pista">Así lo calculó el agente (reglas de producción, teorema de Bayes y lógica difusa):</p>
          <ol className="trace">{d.razonamiento.traza.map((t, i) => <li key={i}>{t}</li>)}</ol>
          <p className="pista">Posición: ascensión recta {d.ra.toFixed(3)}°, declinación {d.dec.toFixed(3)}°.{d.anio_deteccion ? ` Detectado por primera vez en ${d.anio_deteccion}.` : ""}</p>
          {d.nota_survey && <p className="pista">{d.nota_survey}</p>}
        </Tecnico>
      </section>

      <div className="grid dos">
        <section className="glass card">
          <Cabecera titulo="Las fotos de la alerta" materia="VCML" />
          <div className="stamps">
            {ORDEN.map((k) => (
              <figure key={k}>
                <img src={`/api/v1/objetos/${d.oid}/recorte/${k}.png`} alt={`${d.recortes[k].nombre} de ${d.oid}`} loading="lazy" />
                <figcaption className="pista">{d.recortes[k].nombre}</figcaption>
              </figure>
            ))}
            <figure>
              <img src={`/api/v1/objetos/${d.oid}/gradcam.png`} alt={`Zona donde se fijó la red neuronal en ${d.oid}`} loading="lazy" />
              <figcaption className="pista">Dónde miró la red</figcaption>
            </figure>
          </div>
          <p className="pista">La red neuronal: <strong>{d.p_real_frase.toLowerCase()}</strong> ({(d.p_real * 100).toFixed(0)} %).</p>
        </section>

        <section className="glass card">
          <Cabecera titulo="Curva de luz" materia="VCML" />
          <CurvaLuz datos={d.curva} />
          <p className="pista">Arriba es más brillante. {d.curva_descripcion?.join(" ")}</p>
          <SonidoCurva datos={d.curva} />
        </section>

        <section className="glass card">
          <Cabecera titulo="Qué dice cada modelo" />
          <table><thead><tr><th>Modelo</th><th>Materia</th><th>Respuesta</th></tr></thead>
            <tbody>{d.modelos.map((m) => (
              <tr key={m.codigo}><td>{m.modelo}</td><td><Materia m={m.materia} /></td>
                <td>{m.codigo.startsWith("anomalias") ? `Rareza ${m.puntaje.toFixed(2)} de 1 (${d.anomalia_frase.toLowerCase()})` : `${m.salida ?? "—"} (${(m.puntaje * 100).toFixed(0)} %)`}</td></tr>
            ))}</tbody></table>
          <p className="pista">ALeRCE: {d.broker_resumen ?? "sin clasificación del broker."}</p>
          {d.broker.length > 0 && (
            <Tecnico titulo={`Ver las ${d.broker.length} clasificaciones del broker`}>
              <table><tbody>{d.broker.map((b, i) => <tr key={i}><td>{b.clasificador}</td><td>{b.clase}</td><td>{(b.probabilidad * 100).toFixed(0)} %</td></tr>)}</tbody></table>
            </Tecnico>
          )}
        </section>

        <section className="glass card">
          <Cabecera titulo="Revisión humana" />
          <p>Estado: <strong>{d.estado}</strong></p>
          {usuario ? (
            <div className="fila-botones">
              <button className="btn primary" onClick={() => marcar("revisado")}>Marcar como revisado</button>
              <button className="btn" onClick={() => marcar("descartado")}>Descartar</button>
              <button className="btn" onClick={() => marcar("pendiente")}>Volver a pendiente</button>
            </div>
          ) : <button className="btn" onClick={abrir}>Inicia sesión para marcarlo</button>}
          {msg && <p role="status" className="pista">{msg}</p>}
          {d.revisiones.length > 0 && <ul className="frases">{d.revisiones.map((r, i) => <li key={i}>{r.por} lo marcó como «{r.estado}» el {new Date(r.cuando).toLocaleString("es-MX")}{r.comentario ? `: ${r.comentario}` : ""}</li>)}</ul>}
          <p className="pista">{d.aviso}</p>
        </section>
      </div>
    </>
  );
}
