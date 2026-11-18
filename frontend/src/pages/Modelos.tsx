import { Link } from "react-router-dom";
import type { Modelo, Vocab } from "../api";
import { Barras, Linea, MatrizCalor } from "../components/Graficas";
import { Explica } from "../components/Termino";
import { Cabecera, ComoLeer, Materia, Tecnico } from "../components/ui";
import { useApi } from "../hooks";
import { T } from "../textos";

type Res = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
const f3 = (v: unknown) => (typeof v === "number" ? v.toFixed(3) : "—");

export default function Modelos() {
  const m = useApi<Modelo[]>("/modelos");
  const r = useApi<{ vision: Res; curvas: Res; rubin?: Res }>("/resultados");
  const v = useApi<Vocab>("/vocabulario");
  if (m.error || r.error) return <p className="aviso" role="alert">{T.error}</p>;
  if (!m.datos || !r.datos || !v.datos) return <p className="muted">{T.cargando}</p>;
  const vis = r.datos.vision, cur = r.datos.curvas, rub = r.datos.rubin, met = v.datos.metricas;
  const nombre = (c: string) => m.datos!.find((x) => x.codigo === c)?.nombre ?? c;
  const nombresClase = Object.fromEntries(Object.entries(v.datos.clases).map(([k, x]) => [k, x.es]));
  const fila = (x: Modelo) => (
    <tr key={x.codigo}><td>{x.nombre}<Explica titulo={x.nombre}><p>{x.que_hace}</p><p className="pista">Materia: {x.materia === "IA" ? "Inteligencia artificial" : "Visión por computadora y machine learning"} · {x.linea_base ? "línea base (sirve de comparación)" : x.principal ? "modelo elegido con validación" : "candidato que no fue elegido"}</p></Explica>{x.principal && <span className="chip raro" style={{ marginLeft: 6 }}>elegido</span>}</td><td>{x.linea_base ? "Línea base" : "Candidato"}</td>
      <td>{f3(x.metricas.val_auc ?? x.metricas.val_f1_macro)}</td><td>{f3(x.metricas.exactitud)}</td><td>{f3(x.metricas.f1 ?? x.metricas.f1_macro)}</td><td>{f3(x.metricas.auc_roc ?? x.metricas.auc)}</td></tr>
  );
  return (
    <>
      <h1>{T.modelos.titulo}</h1>
      <p className="muted" style={{ maxWidth: 760 }}>Cada modelo se entrenó con una parte de los datos, se eligió con otra (validación) y se midió con una tercera que nunca vio (prueba). Así los números no son de memoria sino de casos nuevos.</p>
      <ComoLeer titulo="Las medidas, en palabras">
        <ul>
          <li><strong>Exactitud:</strong> {met.exactitud}</li><li><strong>F1:</strong> {met.f1}</li>
          <li><strong>AUC:</strong> {met.auc_roc}</li><li><strong>Matriz de confusión:</strong> {met.matriz}</li>
          <li><strong>Validación y prueba:</strong> {met.validacion} {met.prueba}</li>
        </ul>
      </ComoLeer>

      <section className="glass card" style={{ marginTop: 18 }}>
        <Cabecera titulo="¿Es real o es un defecto? (visión)" materia="VCML" />
        <table><thead><tr><th>Modelo</th><th>Papel</th><th>AUC en validación <Explica titulo="AUC"><p>{met.auc_roc}</p><p>{met.validacion}</p></Explica></th><th>Exactitud (prueba) <Explica titulo="Exactitud"><p>{met.exactitud}</p><p>{met.prueba}</p></Explica></th><th>F1 (prueba) <Explica titulo="F1"><p>{met.f1}</p><p>Precisión: {met.precision} Recall: {met.recall}</p></Explica></th><th>AUC (prueba)</th></tr></thead>
          <tbody>{m.datos.filter((x) => x.tarea === "vision").map(fila)}</tbody></table>
        <p className="pista">Se eligió <strong>{nombre(vis.principal)}</strong> porque tuvo el mejor AUC en validación ({f3(vis.validacion?.[vis.principal])}). El puntaje del telescopio no compite: es la referencia, y además se usó para definir qué es «falso».</p>
        <h3>Comparación en prueba (AUC)</h3>
        <Barras resaltar={nombre(vis.principal)} datos={[["vision_regla_rb", vis.base_rb], ["vision_logistica", vis.base_logistica], ["vision_cnn", vis.cnn]].map(([c, x]) => ({ etiqueta: nombre(c as string), valor: (x as Res).auc_roc }))} />
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,380px),1fr))", marginTop: 12 }}>
          <div><h3>Aciertos y errores de la red (prueba) <Explica titulo="Matriz de confusión"><p>{met.matriz}</p></Explica></h3>
            <MatrizCalor matriz={vis.cnn.matriz} clases={["falso", "real"]} nombres={{ falso: "Falso", real: "Real" }} />
            <ComoLeer>La diagonal (en negritas) son los aciertos. Fuera de la diagonal están los errores: arriba a la derecha, falsos que la red creyó reales; abajo a la izquierda, reales que creyó falsos.</ComoLeer></div>
          <div><h3>Cómo aprendió</h3>
            <Linea etiquetaX="época de entrenamiento" series={[{ nombre: "error en entrenamiento", valores: vis.historial.map((h: Res) => h.perdida), color: "var(--text-muted)" }, { nombre: "AUC en validación", valores: vis.historial.map((h: Res) => h.auc_val), color: "var(--accent)" }]} />
            <ComoLeer>Si el error baja y el AUC de validación sube y se mantiene, la red aprendió sin memorizar. Se guardó la época con mejor AUC de validación.</ComoLeer></div>
        </div>
        <h3>Dónde se fija la red (Grad-CAM)</h3>
        <img src="/api/v1/figuras/vision_gradcam.png" alt="Ejemplos de Grad-CAM: arriba la imagen de diferencia, abajo dónde miró la red" style={{ width: "100%", borderRadius: 12, background: "#fff" }} />
        <ComoLeer>Arriba, la imagen de diferencia de ocho casos de prueba (aciertos y errores); abajo, la misma imagen con la atención de la red (más claro = más atención). En los reales suele mirar el punto central; en los falsos, bordes o ruido.</ComoLeer>
      </section>

      {rub?.prueba && (
        <section className="glass card" style={{ marginTop: 18 }}>
          <Cabecera titulo="Rubin: ¿sirve la red de ZTF en otro telescopio?" materia="VCML" />
          <p className="muted" style={{ maxWidth: 760 }}>Los recortes de Rubin miden 31×31 píxeles a 0.2″ por píxel (ZTF: 63×63 a 1″). Primero se probó la red de ZTF tal cual; después se entrenó la misma arquitectura desde cero y también se ajustó la de ZTF con datos de Rubin (aprendizaje por transferencia). El principal se eligió con validación; la prueba solo se reporta.</p>
          <table><thead><tr><th>Modelo</th><th>Papel</th><th>AUC en validación</th><th>Exactitud (prueba)</th><th>F1 (prueba)</th><th>AUC (prueba)</th></tr></thead>
            <tbody>{m.datos.filter((x) => x.tarea === "vision_rubin").map(fila)}</tbody></table>
          <p className="pista">Elegido: <strong>{nombre(rub.principal)}</strong> (AUC en validación {f3(rub.validacion?.[rub.principal])}). La red de ZTF sin reentrenar logra AUC {f3(rub.cambio_de_dominio?.auc_red_ztf_en_rubin)} en Rubin, contra {f3(rub.cambio_de_dominio?.auc_red_ztf_en_ztf)} en ZTF: eso mide el cambio de dominio. Muestra: {rub.n} objetos ({rub.reales} reales y {rub.falsos} falsos).</p>
          <h3>Comparación en prueba (AUC)</h3>
          <Barras resaltar={nombre(rub.principal)} datos={Object.entries(rub.prueba as Record<string, Res>).map(([c, x]) => ({ etiqueta: nombre(c), valor: x.auc_roc }))} />
          <ComoLeer titulo="Qué es «falso» en Rubin">En los datos publicados, ninguna alerta de Rubin se dispara con una detección de confiabilidad menor a 0.5 (no se sabe si el filtro es de Rubin o del broker). Por eso aquí «falso» es una detección única que el clasificador de ALeRCE para Rubin llama artefacto (p ≥ 0.9), y el puntaje de Rubin sí compite como referencia justa porque no interviene en la etiqueta.</ComoLeer>
        </section>
      )}

      <section className="glass card" style={{ marginTop: 18 }}>
        <Cabecera titulo="¿Qué tipo de objeto es? (curvas de luz)" materia="VCML" />
        <table><thead><tr><th>Modelo</th><th>Papel</th><th>F1 en validación <Explica titulo="F1 macro"><p>{met.f1_macro}</p><p>{met.validacion}</p></Explica></th><th>Exactitud (prueba)</th><th>F1 (prueba)</th><th>AUC</th></tr></thead>
          <tbody>{m.datos.filter((x) => x.tarea === "curvas").map(fila)}</tbody></table>
        <ComoLeer titulo="¿Por qué se eligió este modelo?">
          El principal se elige con los datos de <strong>validación</strong>, nunca con los de prueba (si se eligiera con la prueba, el resultado final estaría «arreglado»). En validación ganó <strong>{nombre(cur.principal)}</strong> (F1 {f3(cur.validacion?.[cur.principal])} contra {f3(cur.validacion?.curvas_logistica)} y {f3(cur.validacion?.curvas_random_forest)}).
          {cur.logistica?.f1_macro > cur.random_forest?.f1_macro && cur.principal === "curvas_random_forest" && " En la prueba la regresión logística quedó por encima, pero con tan pocos objetos de prueba esa diferencia cambia mucho de una muestra a otra; por eso no se usa para decidir."}
        </ComoLeer>
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,380px),1fr))" }}>
          <div><h3>Aciertos por clase (prueba)</h3><MatrizCalor matriz={cur.principal_metricas.matriz} clases={cur.principal_metricas.clases} nombres={nombresClase} /></div>
          <div><h3>Qué números de la curva pesan más</h3>
            <Barras formato={(x) => x.toFixed(3)} max={Math.max(...cur.importancia.map((i: Res) => i.media), 0.01)} datos={cur.importancia.slice(0, 8).map((i: Res) => ({ etiqueta: i.variable.replaceAll("_", " "), valor: i.media }))} />
            <ComoLeer>Cuánto empeora el F1 si se revuelve esa variable: entre más larga la barra, más depende el modelo de ella.</ComoLeer></div>
        </div>
      </section>

      <section className="glass card" style={{ marginTop: 18 }}>
        <Cabecera titulo="¿Qué tan raro es? (detector de rarezas)" materia="VCML" />
        <p>Se entrenó solo con las clases «normales» y se probó si marca como raras las clases que nunca vio ({(cur.anomalias_clases_retenidas?.clases_retenidas ?? []).map((c: string) => nombresClase[c] ?? c).join(" y ")}). Resultado: AUC {f3(cur.anomalias_clases_retenidas?.auc)} (0.5 sería adivinar).</p>
      </section>

      <section className="glass card" style={{ marginTop: 18 }}>
        <Cabecera titulo="El agente y el planificador" materia="IA" />
        <p>No son modelos entrenados: razonan con conocimiento escrito (reglas, red de clases, Bayes, lógica difusa) y con búsqueda. Su forma de pensar se ve paso a paso en <Link to="/como-piensa">Cómo piensa SothiX</Link>.</p>
        <Tecnico><p className="pista">Agente basado en utilidad con encadenamiento hacia adelante; planificador por ramificación y acotamiento comparado con una estrategia voraz. Ver el plan en «Plan de observación».</p></Tecnico>
      </section>
      <p style={{ marginTop: 12 }}><Materia m="VCML" /> <Materia m="IA" /></p>
    </>
  );
}
