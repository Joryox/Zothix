import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type { Metricas, Modelo } from "../api";
import { PASOS } from "../components/ComoLoHizo";
import { Materia, Titulo } from "../components/ui";
import { useApi } from "../hooks";

interface Detalle {
  estrellas: number; constelaciones: number; analisis: number; fotos_entrenamiento: number; cuadritos: number;
  modelo: { id: number; nombre: string; exactitud: number; version: number } | null;
}
interface Grupo { casos: number; reconocidos: number; tasa: number; equivocados: number; tasa_10: number | null; casos_10: number; error_px_medio: number | null; segundos_medio: number; segundos_max: number }
/** Lo que escribe `python manage.py evaluar` en frontend/public/metricas/reconocimiento.json. */
interface MetricasReconocimiento {
  fecha: string; semilla: number;
  simulados: Grupo & { por_estrellas: { desde: number; hasta: number | null; casos: number; tasa: number }[] };
  con_brujula: Grupo; con_techos: Grupo & { iou_cielo: number };
  reales: { fotos: number; reconocidas: number; con_constelacion_esperada: number; constelacion_correcta: number;
    lista: { archivo: string; reconocida: boolean; estrellas: number; constelaciones: string[]; segundos: number; esperada: string | null; correcta: boolean | null }[] };
}

const pct = (n: number) => `${(n * 100).toLocaleString("es-MX", { maximumFractionDigits: 1 })} %`;
const fmt = (n: number, d = 1) => n.toLocaleString("es-MX", { maximumFractionDigits: d, minimumFractionDigits: d });

/** Qué hace cada paso, en palabras sencillas (el detalle técnico está en el documento). */
const QUE_HACE: Record<number, string> = {
  1: "Lee la fecha, la hora, el lugar y la cámara guardados dentro de la foto (EXIF). Si la foto se tomó con el botón de cámara, usa además la brújula, la inclinación y el GPS del celular. Nada de esto es obligatorio: sin fecha no se dibujan los planetas, y sin lugar no se dibuja el horizonte.",
  2: "Divide la foto en cuadritos de 32 × 32 píxeles y decide cuáles son cielo y cuáles son techo, árbol, edificio o suelo. Lo decide un modelo que aprendió de fotos marcadas a mano. Así las luces de una casa no se confunden con estrellas.",
  3: "Dentro del cielo, calcula el brillo del fondo por zonas, se queda con los puntos que lo superan claramente y descarta las manchas grandes o alargadas (aviones, focos). De cada estrella guarda su centro y su brillo.",
  4: "Toma las estrellas más brillantes de tres en tres. La forma de cada triángulo no cambia aunque la foto esté girada o tenga otro acercamiento, así que la busca entre los triángulos de un catálogo de unas 5 000 estrellas (como el rastreador de estrellas de un satélite). Cada coincidencia propone una orientación de la cámara; la que explica más estrellas se acepta solo si es al menos mil millones de veces más probable que una casualidad.",
  5: "Con la orientación encontrada proyecta sobre la foto las líneas de las constelaciones, los nombres, los planetas, la Luna y el horizonte. Además estima qué tan oscuro es el cielo con lógica difusa: «si se ven estrellas débiles y el fondo es oscuro, el cielo es rural».",
};

function Matriz({ m }: { m: Metricas }) {
  const [[vn, fp], [fn, vp]] = m.matriz;
  return (
    <table className="matriz">
      <caption className="pista">Matriz de confusión en las fotos de prueba (cuadritos)</caption>
      <thead><tr><th scope="col"><span className="sr-only">En realidad</span></th><th scope="col">El modelo dijo: no es cielo</th><th scope="col">El modelo dijo: cielo</th></tr></thead>
      <tbody>
        <tr><th scope="row">En realidad: no es cielo</th><td>{vn.toLocaleString("es-MX")} bien</td><td>{fp.toLocaleString("es-MX")} mal</td></tr>
        <tr><th scope="row">En realidad: cielo</th><td>{fn.toLocaleString("es-MX")} mal</td><td>{vp.toLocaleString("es-MX")} bien</td></tr>
      </tbody>
    </table>
  );
}

function Modelos() {
  const modelos = useApi<Modelo[]>("/modelos");
  if (modelos.error) return <p className="pista">No se pudieron leer los modelos.</p>;
  if (!modelos.datos) return <p className="pista">Cargando los modelos…</p>;
  if (!modelos.datos.length) return <p className="pista">Todavía no hay modelos entrenados (python manage.py entrenar_segmentacion).</p>;
  const activo = modelos.datos.find((x) => x.activo);
  return (
    <>
      <table>
        <thead><tr><th>Modelo</th><th>Exactitud</th><th>IoU del cielo</th><th>Precisión</th><th>Sensibilidad</th><th>Fotos</th></tr></thead>
        <tbody>
          {modelos.datos.map((x) => (
            <tr key={x.id}>
              <td>{x.nombre}{x.activo && <span className="chip">el que se usa</span>}</td>
              <td className="mono">{pct(x.exactitud)}</td><td className="mono">{fmt(x.iou, 3)}</td>
              <td className="mono">{pct(x.precision)}</td><td className="mono">{pct(x.sensibilidad)}</td>
              <td className="mono">{x.fotos_entrenamiento} + {x.fotos_prueba}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="pista">Medido en {activo?.fotos_prueba ?? "las"} fotos de prueba que ningún modelo vio al aprender. Exactitud: cuadritos bien clasificados. IoU: qué tanto se encima el cielo detectado con el cielo real (1 = perfecto). «Fotos»: de entrenamiento + de prueba.</p>
      {activo && <Matriz m={activo.metricas} />}
      {activo?.metricas.por_escena && (
        <table>
          <caption className="pista">Exactitud del modelo que se usa, por tipo de foto</caption>
          <thead><tr><th>Escena</th><th>Fotos</th><th>Exactitud</th><th>IoU</th></tr></thead>
          <tbody>
            {Object.entries(activo.metricas.por_escena).map(([k, v]) => (
              <tr key={k}><td>{k}</td><td className="mono">{v.fotos}</td><td className="mono">{pct(v.exactitud)}</td><td className="mono">{fmt(v.iou, 3)}</td></tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}

function Reconocimiento() {
  const [m, setM] = useState<MetricasReconocimiento | null>(null);
  const [falta, setFalta] = useState(false);
  useEffect(() => {
    fetch("/metricas/reconocimiento.json").then((r) => (r.ok ? r.json() : Promise.reject())).then(setM).catch(() => setFalta(true));
  }, []);
  if (falta) return <p className="pista">Aún no se han medido (python manage.py evaluar).</p>;
  if (!m) return <p className="pista">Cargando las métricas…</p>;
  const filas: [string, Grupo][] = [["Cielos simulados, a ciegas", m.simulados], ["Cielos simulados, con la brújula", m.con_brujula], ["Cielos simulados con techos y árboles", m.con_techos]];
  return (
    <>
      <table>
        <thead><tr><th>Prueba</th><th>Casos</th><th>Reconocidos</th><th>Con 10 o más estrellas</th><th>Equivocados</th><th>Error medio</th><th>Tiempo medio</th></tr></thead>
        <tbody>
          {filas.map(([nombre, g]) => (
            <tr key={nombre}><td>{nombre}</td><td className="mono">{g.casos}</td><td className="mono">{pct(g.tasa)}</td><td className="mono">{g.tasa_10 != null ? pct(g.tasa_10) : "—"}</td><td className="mono">{g.equivocados}</td>
              <td className="mono">{g.error_px_medio != null ? `${fmt(g.error_px_medio, 2)} px` : "—"}</td><td className="mono">{fmt(g.segundos_medio, 2)} s</td></tr>
          ))}
          <tr><td>Fotos reales (Wikimedia)</td><td className="mono">{m.reales.fotos}</td><td className="mono">{m.reales.reconocidas}</td><td className="mono">—</td><td className="mono">—</td><td className="mono">—</td><td className="mono">—</td></tr>
        </tbody>
      </table>
      <table>
        <caption className="pista">Cielos simulados: reconocidos según cuántas estrellas se ven</caption>
        <thead><tr><th>Estrellas en la foto</th><th>Casos</th><th>Reconocidos</th></tr></thead>
        <tbody>{m.simulados.por_estrellas.map((f) => <tr key={f.desde}><td>{f.hasta == null ? `${f.desde} o más` : `${f.desde} a ${f.hasta}`}</td><td className="mono">{f.casos}</td><td className="mono">{pct(f.tasa)}</td></tr>)}</tbody>
      </table>
      {m.reales.con_constelacion_esperada > 0 && (
        <p>En {m.reales.con_constelacion_esperada} fotos reales el título dice qué constelación aparece (por ejemplo «Orion over…»): el sistema la encontró en {m.reales.constelacion_correcta}.</p>
      )}
      <p className="pista">«Equivocados»: reconocimientos aceptados con la orientación equivocada (más de 1° de error). Cielos simulados: el simulador dibuja el cielo desde una orientación al azar, con ruido y estrellas falsas, y se compara con la respuesta conocida. Medido el {m.fecha} con semilla {m.semilla}.</p>
    </>
  );
}

export default function ComoFunciona() {
  const det = useApi<Detalle>("/salud/detalle");
  return (
    <>
      <Titulo titulo="Cómo funciona">
        SothiX es un sistema cliente-servidor: el navegador envía la foto y dibuja el resultado; el servidor hace los 5
        pasos y guarda lo que encontró en la base de datos.
      </Titulo>

      <section className="glass card" aria-labelledby="cliente-servidor">
        <h2 id="cliente-servidor">Cliente y servidor</h2>
        <div className="flujo" role="img" aria-label="El navegador envía la foto por internet al servidor; el servidor responde con lo que reconoció">
          <div className="caja"><strong>Cliente</strong><span className="pista">El navegador de cualquier computadora o celular. Descarga la interfaz, envía la foto y dibuja la respuesta.</span></div>
          <div className="flecha" aria-hidden="true">⇄<span className="pista">HTTPS</span></div>
          <div className="caja"><strong>Servidor</strong><span className="pista">Una máquina en internet (Amazon EC2) con Django, que hace los 5 pasos, y Oracle, que guarda el catálogo, los modelos y los análisis.</span></div>
        </div>
        {det.datos && (
          <p className="pista">
            Ahora mismo en la base de datos: {det.datos.estrellas.toLocaleString("es-MX")} estrellas, {det.datos.constelaciones} constelaciones,
            {" "}{det.datos.analisis.toLocaleString("es-MX")} análisis, {det.datos.fotos_entrenamiento} fotos de entrenamiento con {det.datos.cuadritos.toLocaleString("es-MX")} cuadritos marcados.
            {det.datos.modelo && ` El cielo se separa con: ${det.datos.modelo.nombre} (versión ${det.datos.modelo.version}).`}
          </p>
        )}
      </section>

      {PASOS.map((p) => (
        <section key={p.n} className="glass card" aria-labelledby={`paso-${p.n}`}>
          <div className="cabecera">
            <h2 id={`paso-${p.n}`}><span className="num">{p.n}</span>{p.titulo}</h2>
            {p.materia && <Materia m={p.materia} />}
          </div>
          <p>{QUE_HACE[p.n]}</p>
          <p className="pista">Técnica: {p.tecnica}.</p>
          {p.n === 2 && <Modelos />}
          {p.n === 4 && <Reconocimiento />}
        </section>
      ))}

      <p><Link className="btn primary" to="/analizar">Probar con una foto</Link></p>
    </>
  );
}
