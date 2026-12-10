import { Link } from "react-router-dom";
import { Cielo } from "../components/Cielo";

/** Portada: una sola acción principal (tomar una foto del cielo) y dos puertas. Lo demás vive en «Más». */
export default function Inicio() {
  return (
    <>
      <section className="glass hero">
        <Cielo />
        <h1>Toma una foto del cielo</h1>
        <p className="muted">SothiX te dice qué hay arriba y qué tan oscuro está tu cielo. Sin internet; la foto no se guarda.</p>
        <Link className="btn primary grande" to="/tu-cielo">Mira tu cielo</Link>
      </section>
      <nav className="grid dos" aria-label="Otras cosas que hace SothiX">
        <Link className="glass card puerta" to="/panel">
          <strong>Supernovas por revisar →</strong>
          <span className="muted">Alertas reales de ZTF y Rubin, ordenadas por IA.</span>
        </Link>
        <Link className="glass card puerta" to="/preguntale">
          <strong>Pregúntale a SothiX →</strong>
          <span className="muted">Responde con sus propios datos, sin ChatGPT.</span>
        </Link>
      </nav>
    </>
  );
}
