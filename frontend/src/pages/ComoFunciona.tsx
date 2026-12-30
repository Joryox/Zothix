import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ESCENAS, type Metricas, type Modelo } from "../api";
import { PASOS } from "../components/ComoLoHizo";
import { Materia, Titulo } from "../components/ui";
import { useApi } from "../hooks";

interface Detalle {
  estrellas: number; constelaciones: number; analisis: number; fotos_entrenamiento: number; cuadritos: number;
  modelo: { id: number; nombre: string; exactitud: number; version: number } | null;
}
interface Grupo { casos: number; reconocidos: number; tasa: number; equivocados: number; tasa_10: number | null; casos_10: number; error_px_medio: number | null }
interface Espejo { casos: number; aceptados: number; mayor_evidencia: number }
interface Examen { fotos: number; reconocidas: number; correctas: number; equivocadas: number }
interface CuentaLuna { reconocidas: number; otra_luz: number; focos_parece: number; focos_seguro: number }
interface GrupoLuna { lunas: number; focos: number; solo_foto: CuentaLuna; con_fecha: CuentaLuna }
interface CuentaSol { reconocidos: number; otra_luz: number; otras_parece: number; otras_seguro: number }
interface GrupoSol { soles: number; otras: number; solo_foto: CuentaSol; sin_datos: CuentaSol; con_fecha: CuentaSol }
/** Lo que escribe `python manage.py evaluar` en frontend/public/metricas/reconocimiento.json. */
interface MetricasReconocimiento {
  fecha: string; semilla: number;
  simulados: Grupo & { por_estrellas: { desde: number; hasta: number | null; casos: number; tasa: number }[] };
  con_brujula: Grupo; con_techos: Grupo & { iou_cielo: number };
  espejo: { simulados: Espejo; fotos?: Espejo };
  reales?: { fotos: number; reconocidas: number };
  examen?: { aptas: Examen; no_aptas: Examen; celular: Examen; camara: Examen };
  luna?: { ajuste: GrupoLuna; examen: GrupoLuna };
  sol?: GrupoSol;
  tiempos?: { fotos: number; medio: number; maximo: number };
}

const fmt = (n: number, d = 1) => n.toLocaleString("es-MX", { maximumFractionDigits: d, minimumFractionDigits: d });
const pct = (n: number) => `${fmt(n * 100)} %`;

/** Qué hace cada paso, en palabras sencillas (el detalle técnico está en el documento). */
const QUE_HACE: Record<number, string> = {
  1: "Lee la fecha, la hora, el lugar y la cámara guardados dentro de la foto (EXIF). Si la foto se tomó con «Apuntar al cielo», usa además la brújula, la inclinación y el lugar que medía el celular en ese instante. Nada de esto es obligatorio: sin fecha no se dibujan los planetas, y sin lugar no se dibuja el horizonte.",
  2: "Divide la foto en cuadritos de 32 × 32 píxeles y decide cuáles son cielo y cuáles son techo, árbol, edificio o suelo. Lo decide un modelo que aprendió de fotos ya marcadas. Así las luces de una casa no se confunden con estrellas.",
  3: "Dentro del cielo, resta dos copias borrosas de la foto: lo que cambia despacio (el resplandor de la ciudad, una nube) se cancela y los puntos de luz quedan resaltados. Se queda con los que sobresalen al menos 5 veces el ruido y descarta lo alargado (cables, aviones). De cada estrella guarda su centro y su brillo. Las luces grandes van aparte, porque pueden ser la Luna o un foco. Si la foto es de día, busca el Sol: tres redes neuronales pequeñas miran, de cerca y de lejos, las luces que más resaltan, y dicen cuánto se parece cada una al Sol.",
  4: "Toma las estrellas más brillantes de tres en tres. La forma de cada triángulo no cambia aunque la foto esté girada o tenga otro acercamiento, así que la busca entre los triángulos de un catálogo de unas 5 000 estrellas (como el rastreador de estrellas de un satélite). Cada coincidencia propone una orientación de la cámara; la que explica más estrellas se acepta solo si es al menos mil millones de veces más probable que una casualidad. Si no alcanza, lo intenta con las estrellas de otras partes de la foto; y si nada alcanza, dice que no pudo. Después revisa las luces grandes con 12 reglas, 9 para la Luna y 3 para el Sol: calcula dónde estaban a esa hora en ese lugar y lo compara con la luz de la foto. Otras 2 reglas revisan si la fecha y el lugar pueden ser ciertos. Por eso puede responder «Es la Luna», «Casi seguro», «Parece» o «No es», y decir cómo lo supo.",
  5: "Con la orientación encontrada proyecta sobre la foto las líneas de las constelaciones, los nombres y el horizonte. La Luna y los planetas llevan un círculo: lleno si se ven en la foto y punteado si solo se calculó dónde deberían estar. Además estima qué tan oscuro es el cielo con lógica difusa: «si se ven estrellas débiles y el fondo es oscuro, el cielo es rural».",
  6: "Explica con frases cortas qué se ve, usando solo lo que midió, el catálogo y las fichas que ya aprobó una persona. Después, un sistema experto recomienda qué buscar esta noche: calcula qué hay arriba a esa hora, le da un puntaje a cada cosa con 8 reglas y dice cuál regla pesó más. Por ejemplo: «si una figura de la foto apunta hacia ella, conviene». No usa un modelo de lenguaje como ChatGPT, porque a veces inventan.",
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
        <thead><tr><th>Modelo</th><th>Validación</th><th>Exactitud</th><th>IoU del cielo</th><th>Precisión</th><th>Sensibilidad</th><th>Fotos</th></tr></thead>
        <tbody>
          {modelos.datos.map((x) => (
            <tr key={x.id}>
              <td>{x.nombre}{x.activo && <span className="chip">el que se usa</span>}</td>
              <td className="mono">{x.metricas.validacion ? pct(x.metricas.validacion.exactitud) : "—"}</td>
              <td className="mono">{pct(x.exactitud)}</td><td className="mono">{fmt(x.iou, 3)}</td>
              <td className="mono">{pct(x.precision)}</td><td className="mono">{pct(x.sensibilidad)}</td>
              <td className="mono">{x.fotos_entrenamiento} + {x.fotos_prueba}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="pista">«Validación»: con ella se elige el modelo. Se aprende con una parte de las fotos de entrenamiento, se mide con las que quedaron fuera y se promedia. Lo demás se mide en {activo?.fotos_prueba ?? "las"} fotos de prueba de otros autores, que ningún modelo vio al aprender. Exactitud: cuadritos bien clasificados. IoU: qué tanto se encima el cielo detectado con el cielo real (1 = perfecto). «Fotos»: de entrenamiento + de prueba.</p>
      {activo && <Matriz m={activo.metricas} />}
      {activo?.metricas.por_escena && (
        <table>
          <caption className="pista">Exactitud del modelo que se usa, por tipo de foto</caption>
          <thead><tr><th>Escena</th><th>Fotos</th><th>Exactitud</th><th>IoU</th></tr></thead>
          <tbody>
            {Object.entries(activo.metricas.por_escena).map(([k, v]) => (
              <tr key={k}><td>{ESCENAS[k] ?? k}</td><td className="mono">{v.fotos}</td><td className="mono">{pct(v.exactitud)}</td><td className="mono">{fmt(v.iou, 3)}</td></tr>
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
  const filas: [string, Grupo][] = [["Cielos simulados, a ciegas", m.simulados], ["Cielos simulados, con la brújula", m.con_brujula], ["Dibujados con un techo y un foco (pasos 2, 3 y 4)", m.con_techos]];
  const examen = (m.examen ? [["Examen: fotos nuevas aptas, de celular", m.examen.celular], ["Examen: fotos nuevas aptas, de cámara", m.examen.camara],
    ["Examen: no aptas (se espera «no pude reconocer»)", m.examen.no_aptas]] as [string, Examen][] : []).filter(([, g]) => g.fotos > 0);
  return (
    <>
      <table>
        <caption className="pista">Cielos simulados: se sabe la respuesta exacta</caption>
        <thead><tr><th>Prueba</th><th>Casos</th><th>Reconocidos</th><th>Con 10 o más estrellas</th><th>Equivocados</th><th>Error medio</th></tr></thead>
        <tbody>
          {filas.map(([nombre, g]) => (
            <tr key={nombre}><td>{nombre}</td><td className="mono">{g.casos}</td><td className="mono">{pct(g.tasa)}</td><td className="mono">{g.tasa_10 != null ? pct(g.tasa_10) : "—"}</td><td className="mono">{g.equivocados}</td>
              <td className="mono">{g.error_px_medio != null ? `${fmt(g.error_px_medio, 2)} px` : "—"}</td></tr>
          ))}
        </tbody>
      </table>
      <table>
        <caption className="pista">Cielos simulados: reconocidos según cuántas estrellas se ven</caption>
        <thead><tr><th>Estrellas en la foto</th><th>Casos</th><th>Reconocidos</th></tr></thead>
        <tbody>{m.simulados.por_estrellas.map((f) => <tr key={f.desde}><td>{f.hasta == null ? `${f.desde} o más` : `${f.desde} a ${f.hasta}`}</td><td className="mono">{f.casos}</td><td className="mono">{pct(f.tasa)}</td></tr>)}</tbody>
      </table>
      {(m.examen || m.reales) && (
        <table>
          <caption className="pista">Fotos reales</caption>
          <thead><tr><th>Grupo</th><th>Fotos</th><th>Reconocidas</th><th>Equivocadas</th></tr></thead>
          <tbody>
            {examen.map(([nombre, g]) => (
              <tr key={nombre}><td>{nombre}</td><td className="mono">{g.fotos}</td><td className="mono">{g.reconocidas} ({pct(g.reconocidas / g.fotos)})</td><td className="mono">{g.equivocadas}</td></tr>
            ))}
            {m.reales && <tr><td>De desarrollo: con ellas se corrigió el programa, así que no valen como examen</td><td className="mono">{m.reales.fotos}</td><td className="mono">{m.reales.reconocidas}</td><td className="mono">—</td></tr>}
          </tbody>
        </table>
      )}
      {m.luna && (
        <table>
          <caption className="pista">La Luna: {m.luna.examen.lunas} fotos nuevas con ella y {m.luna.examen.focos} con focos encendidos y sin Luna</caption>
          <thead><tr><th>Qué se sabe</th><th>Encontró la Luna</th><th>Dijo «parece la Luna» de un foco</th><th>Dijo «es» o «casi seguro» de un foco</th></tr></thead>
          <tbody>
            {([["Solo la foto", m.luna.examen.solo_foto], ["También la fecha y el lugar", m.luna.examen.con_fecha]] as [string, CuentaLuna][]).map(([nombre, g]) => (
              <tr key={nombre}><td>{nombre}</td><td className="mono">{g.reconocidas} de {m.luna!.examen.lunas}</td><td className="mono">{g.focos_parece} de {m.luna!.examen.focos}</td><td className="mono">{g.focos_seguro}</td></tr>
            ))}
          </tbody>
        </table>
      )}
      {m.sol && (
        <table>
          <caption className="pista">El Sol: {m.sol.soles} fotos nuevas con él y {m.sol.otras} sin él (nubes, atardeceres, focos y la Luna)</caption>
          <thead><tr><th>Qué se sabe</th><th>Encontró el Sol</th><th>Dijo «parece el Sol» sin que saliera</th><th>Dijo «es» o «casi seguro» sin que saliera</th></tr></thead>
          <tbody>
            {([["La foto como la guardó la cámara", m.sol.solo_foto], ["Sin los datos de la cámara (WhatsApp los borra)", m.sol.sin_datos], ["También la fecha y el lugar", m.sol.con_fecha]] as [string, CuentaSol][]).map(([nombre, g]) => (
              <tr key={nombre}><td>{nombre}</td><td className="mono">{g.reconocidos} de {m.sol!.soles}</td><td className="mono">{g.otras_parece} de {m.sol!.otras}</td><td className="mono">{g.otras_seguro}</td></tr>
            ))}
          </tbody>
        </table>
      )}
      <p>
        <strong>¿Inventa respuestas?</strong> Una foto en espejo tiene los mismos puntos de luz, pero ese cielo no existe: si el sistema la «reconociera», estaría inventando.
        Aceptó {m.espejo.simulados.aceptados} de {m.espejo.simulados.casos} cielos simulados en espejo{m.espejo.fotos && ` y ${m.espejo.fotos.aceptados} de ${m.espejo.fotos.casos} fotos reales en espejo`}.
      </p>
      <p className="pista">
        «Equivocados»: reconocimientos aceptados con la orientación equivocada (más de 1° de error). El simulador elige una orientación al azar, agrega ruido y estrellas falsas, y se compara con la respuesta conocida.
        {m.examen && " Examen: fotos que no se usaron ni para entrenar ni para corregir el programa; «aptas» son las que a simple vista muestran al menos 10 estrellas, y se anotaron antes de probar."}
        {m.tiempos && ` Una foto completa tarda en promedio ${fmt(m.tiempos.medio)} s (la más lenta, ${fmt(m.tiempos.maximo)} s) en la computadora del equipo.`}
        {" "}Medido el {m.fecha} con semilla {m.semilla}.
      </p>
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
          <div className="caja"><strong>Servidor</strong><span className="pista">Una máquina en internet (Amazon EC2) con Django, que hace los 6 pasos, y Oracle, que guarda el catálogo, los modelos y los análisis.</span></div>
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
            {p.materias.map((m) => <Materia key={m} m={m} />)}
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
