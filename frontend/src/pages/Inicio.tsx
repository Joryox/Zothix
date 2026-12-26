import { Link } from "react-router-dom";
import { PASOS } from "../components/ComoLoHizo";
import { Materia } from "../components/ui";
import { useApi } from "../hooks";

interface Totales { total: number; reconocidos: number }

export default function Inicio() {
  const tot = useApi<Totales>("/analisis?n=1");
  return (
    <>
      <section className="glass hero">
        <h1>Reconoce las estrellas en una foto del cielo</h1>
        <p className="muted">
          Toma una foto del cielo de noche con el celular. SothiX encuentra las estrellas, reconoce cuáles son y dibuja
          encima las constelaciones, los planetas y la Luna.
        </p>
        <Link className="btn primary grande" to="/analizar">Analizar una foto del cielo</Link>
        {tot.datos && tot.datos.total > 0 && (
          <p className="pista">{tot.datos.total.toLocaleString("es-MX")} fotos analizadas · {tot.datos.reconocidos.toLocaleString("es-MX")} reconocidas</p>
        )}
      </section>

      <section className="glass card" aria-labelledby="pasos-inicio">
        <h2 id="pasos-inicio">Cómo lo hace, en 5 pasos</h2>
        <ol className="pasos-inicio">
          {PASOS.map((p) => (
            <li key={p.n}>
              <span className="num">{p.n}</span>
              <div><strong>{p.titulo}</strong><span className="pista">{p.tecnica}</span></div>
              <span className="materias">{p.materias.map((m) => <Materia key={m} m={m} />)}</span>
            </li>
          ))}
        </ol>
        <Link to="/como-funciona">Ver cada paso con detalle y las métricas medidas</Link>
      </section>

      <div className="grid dos">
        <Link to="/planetario" className="glass card puerta">
          <h2>Planetario</h2>
          <p className="muted">El cielo de ahora, o de otra hora, visto desde el lugar que elijas: constelaciones, planetas y Luna.</p>
        </Link>
        <Link to="/entrenamiento" className="glass card puerta">
          <h2>Fotos de entrenamiento</h2>
          <p className="muted">Las fotos con las que el modelo aprendió a separar el cielo de techos, árboles y edificios.</p>
        </Link>
      </div>
    </>
  );
}
