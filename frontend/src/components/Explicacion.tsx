import { Link } from "react-router-dom";
import type { Noche, Resultado } from "../api";

/** Reglas a las que les falta la dirección, que sale de «Apuntar al cielo»; a las demás les falta la fecha o el lugar. */
const PIDEN_DIRECCION = [6, 8];

/** Qué se ve en la foto, con las frases que escribió el servidor (paso 6). Aquí no se agrega nada. */
export function Explicacion({ r, escribirDatos }: { r: Resultado; escribirDatos: () => void }) {
  const e = r.explicacion;
  const demas = [...e.que_ves.slice(1), e.oscuridad, ...e.lo_que_si_se].filter(Boolean);
  return (
    <>
      <p className="grande" role="status">{e.que_ves[0] ?? r.mensaje}</p>
      {demas.length > 0 && <p>{demas.join(" ")}</p>}
      {e.ficha && (
        <details className="tecnico">
          <summary>Saber más: {e.ficha.nombre}</summary>
          <p>
            {e.ficha.como_encontrarla} {e.ficha.dato}{" "}
            <a className="pista" href={e.ficha.fuente_url} target="_blank" rel="noopener noreferrer">Fuente</a>
          </p>
        </details>
      )}
      {e.aviso && <p className="aviso">{e.aviso}</p>}
      {e.como_lo_supe && <p><strong>Cómo lo supe:</strong> {e.como_lo_supe}</p>}
      {e.consejos.length > 0 && <p><strong>Para la próxima foto:</strong> {e.consejos.map((c) => c.texto).join(" ")}</p>}
      {e.pregunta && (
        <p className="aviso">
          {e.pregunta}{" "}
          {PIDEN_DIRECCION.includes((r.sol ?? r.luna)?.regla ?? 0) ? <Link className="btn chico con-brujula" to="/apuntar">Apuntar al cielo</Link>
            : <button className="btn chico" onClick={escribirDatos}>Escribir la fecha y el lugar</button>}
        </p>
      )}
    </>
  );
}

/** Hasta tres cosas que buscar esta noche, y por qué. Las eligió el sistema experto del servidor. */
export function Recomendacion({ noche }: { noche: Noche }) {
  return (
    <section className="glass card" aria-labelledby="recomienda">
      <h2 id="recomienda">La IA te recomienda</h2>
      <p className="pista">{noche.cuando}{noche.lugar && !noche.nota ? `, desde ${noche.lugar}` : ""}. {noche.nota}</p>
      <ol className="recomendadas">
        {noche.lista.map((x) => (
          <li key={x.clave}>
            <strong>{x.frase}</strong> {x.donde}
            <span className="pista">Por qué: {x.porque}</span>
          </li>
        ))}
      </ol>
      {noche.lista.length === 0 && <p>A esa hora no hay nada que se vea bien desde ahí.</p>}
    </section>
  );
}
