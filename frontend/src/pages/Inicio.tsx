import { Link } from "react-router-dom";
import { Cielo } from "../components/Cielo";

/** Portada: una sola acción principal (tomar una foto del cielo) y dos puertas secundarias. Todo lo demás vive en «Más». */
export default function Inicio() {
  return (
    <>
      <section className="glass hero inicio">
        <Cielo />
        <h1>Toma una foto del cielo</h1>
        <p className="muted inicio-sub">
          SothiX te dice qué hay arriba en ese momento (constelaciones, Luna y los objetos que vigila) y qué tan oscuro está
          tu cielo. Usa visión por computadora e inteligencia artificial propias, <strong>funciona sin internet</strong> y la
          foto nunca se guarda.
        </p>
        <Link className="btn primary inicio-cta" to="/tu-cielo">📷 Mira tu cielo</Link>
        <p className="pista">Con tu celular, abre la cámara directo; en la computadora, elige una foto o prueba un ejemplo.</p>
      </section>

      <section className="grid inicio-puertas" aria-label="Otras cosas que hace SothiX">
        <Link className="glass card puerta" to="/panel">
          <strong>Supernovas por revisar →</strong>
          <span className="muted">Alertas reales de los telescopios ZTF y Rubin, ordenadas por un agente de IA para observarlas desde México.</span>
        </Link>
        <Link className="glass card puerta" to="/preguntale">
          <strong>Pregúntale a SothiX →</strong>
          <span className="muted">«¿Qué miro esta noche?», «¿dónde está la IA?»: responde con sus propios datos, sin ChatGPT.</span>
        </Link>
      </section>
      <p className="pista" style={{ textAlign: "center", marginTop: 16 }}>
        ¿Quieres ver cómo funciona por dentro? Abre el menú <strong>Más</strong>.
      </p>
    </>
  );
}
