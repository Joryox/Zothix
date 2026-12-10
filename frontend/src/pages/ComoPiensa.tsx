import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import type { Candidato, Modelo, Recorrido } from "../api";
import { CurvaLuz } from "../components/CurvaLuz";
import { Explica, Termino } from "../components/Termino";
import { Cabecera, Medidor, Tecnico, Titulo } from "../components/ui";
import { useVocab } from "../components/Vocab";
import { useApi } from "../hooks";
import { T } from "../textos";

/** «Cómo funciona»: el recorrido de una alerta real, paso a paso, y los modelos con sus resultados medidos. */
export default function ComoPiensa() {
  const [q, setQ] = useSearchParams();
  const lista = useApi<Candidato[]>("/candidatos?limite=10");
  const cid = q.get("c");
  const { datos: r, error } = useApi<Recorrido>(cid ? `/recorrido/${cid}` : "/recorrido");
  const reducir = useReducedMotion();
  const [i, setI] = useState(0);
  const [todos, setTodos] = useState(false);
  const [auto, setAuto] = useState(false);
  const total = (r?.pasos.length ?? 7) + 1; // + resultado
  const ir = useCallback((k: number) => setI(Math.max(0, Math.min(total - 1, k))), [total]);
  useEffect(() => { setI(0); }, [cid]);
  useEffect(() => {
    if (!auto || reducir) return;
    if (i >= total - 1) { setAuto(false); return; }
    const t = setTimeout(() => setI((x) => x + 1), 3200);
    return () => clearTimeout(t);
  }, [auto, i, total, reducir]);
  // ← → Inicio y Fin mueven el recorrido, pero solo con el foco dentro de él (no en toda la ventana).
  const tecla = (e: KeyboardEvent<HTMLElement>) => {
    const destino: Record<string, number> = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: total - 1 };
    if (!(e.key in destino) || !e.currentTarget.contains(e.target as Node)) return; // una ventana emergente no cuenta
    e.preventDefault(); setAuto(false); ir(destino[e.key]);
  };
  const toque = useRef<number | null>(null);
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  const paso = r && i < r.pasos.length ? r.pasos[i] : null;
  return (
    <>
      <Titulo titulo="Cómo funciona SothiX">El recorrido de una alerta real, de la foto del telescopio al horario de observación.</Titulo>
      <div className="barra-herr">
        <label className="pista" htmlFor="cand">Alerta:</label>
        <select id="cand" value={r?.candidato_id ?? ""} onChange={(e) => setQ({ c: e.target.value })}>
          {lista.datos?.map((c) => <option key={c.id} value={c.id}>{c.oid} · {c.clase.es}</option>)}
        </select>
        <button className="btn" onClick={() => setTodos(!todos)} aria-pressed={todos}>{todos ? "Paso a paso" : "Todos los pasos"}</button>
        {!todos && !reducir && <button className="btn" onClick={() => setAuto(!auto)} aria-pressed={auto}>{auto ? "Pausar" : "Reproducir"}</button>}
        {!todos && <button className="btn" onClick={() => { setAuto(false); ir(total - 1); }}>Saltar al resultado</button>}
      </div>
      {!r ? <p className="muted">{T.cargando}</p> : todos ? (
        <ol className="lista-pasos">{r.pasos.map((p) => <li key={p.n}><Tarjeta p={p} oid={r.oid} /></li>)}<li><Resultado r={r} /></li></ol>
      ) : (
        <section className="recorrido" tabIndex={0} role="group" aria-label="Recorrido paso a paso" onKeyDown={tecla}
          onTouchStart={(e) => { toque.current = e.touches[0].clientX; }}
          onTouchEnd={(e) => { if (toque.current === null) return; const dx = e.changedTouches[0].clientX - toque.current; toque.current = null; if (Math.abs(dx) > 50) { setAuto(false); ir(i + (dx < 0 ? 1 : -1)); } }}>
          <nav className="indicador" aria-label="Pasos del recorrido">
            {r.pasos.map((p, k) => (
              <button key={p.n} className={`punto-paso ${k === i ? "activo" : ""} ${k < i ? "hecho" : ""}`} onClick={() => { setAuto(false); ir(k); }} aria-current={k === i ? "step" : undefined} aria-label={`Paso ${p.n}: ${p.titulo}`}>{p.n}</button>
            ))}
            <button className={`punto-paso ${i === total - 1 ? "activo" : ""}`} onClick={() => { setAuto(false); ir(total - 1); }} aria-label="Resultado">✓</button>
          </nav>
          <p className="pista" aria-live="polite">{paso ? `Paso ${paso.n} de ${r.pasos.length}` : "Resultado"} · usa ← → o desliza</p>
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={i} initial={reducir ? false : { opacity: 0, x: 16 }} animate={{ opacity: 1, x: 0 }} exit={reducir ? undefined : { opacity: 0, x: -16 }} transition={{ duration: 0.22 }}>
              {paso ? <Tarjeta p={paso} oid={r.oid} /> : <Resultado r={r} />}
            </motion.div>
          </AnimatePresence>
          <div className="fila-botones">
            <button className="btn" onClick={() => { setAuto(false); ir(i - 1); }} disabled={i === 0}>← Anterior</button>
            <button className="btn primary" onClick={() => { setAuto(false); ir(i + 1); }} disabled={i === total - 1}>Siguiente →</button>
          </div>
        </section>
      )}
      <Modelos />
    </>
  );
}

function Resultado({ r }: { r: Recorrido }) {
  const p6 = r.pasos.find((p) => p.n === 6), p7 = r.pasos.find((p) => p.n === 7);
  return (
    <section className="glass card">
      <Cabecera titulo="Resultado" materia="IA" />
      <p><strong className="mono">{r.oid}</strong> · {r.clase.es}</p>
      <p>{p6?.texto}</p><p>{p7?.texto}</p>
      <Link className="btn" to={`/candidato/${r.candidato_id}`}>Ver la ficha completa</Link>
    </section>
  );
}

function Tarjeta({ p, oid }: { p: Recorrido["pasos"][number]; oid: string }) {
  const d = p.datos as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
  return (
    <section className="glass card">
      <Cabecera titulo={`${p.n}. ${p.titulo}`} materia={p.materia} />
      <p>{p.texto}</p>
      {p.n === 1 && <div className="stamps">{(d.recortes as { tipo: string; nombre: string; detalle: string }[]).map((x) => (
        <figure key={x.tipo}><img src={`/api/v1/objetos/${oid}/recorte/${x.tipo}.png`} alt={x.nombre} loading="lazy" /><figcaption className="pista">{x.nombre}</figcaption></figure>))}</div>}
      {p.n === 2 && <div className="stamps"><figure><img src={d.gradcam} alt="Mapa de calor Grad-CAM" loading="lazy" /><figcaption className="pista"><Termino t="Grad-CAM" />: lo más claro es donde miró la red</figcaption></figure>
        <div><p className="pista">Probabilidad de ser real</p><Medidor valor={d.p_real} etiqueta="Probabilidad de ser real" /><strong>{(d.p_real * 100).toFixed(0)} %</strong></div></div>}
      {p.n === 3 && <>{d.curva?.length > 1 && <CurvaLuz datos={d.curva} />}<ul>{(d.descripcion as string[]).map((t, k) => <li key={k}>{t}</li>)}</ul></>}
      {p.n === 4 && d.anomalia != null && <><p className="pista">Rareza (0 = común, 1 = muy rara)</p><Medidor valor={d.anomalia} etiqueta="Rareza" /></>}
      {p.n === 5 && <><ul className="frases">{(d.frases as string[]).map((f, k) => <li key={k}>{f}</li>)}</ul>
        <Tecnico><p className="pista"><Termino t="Bayes">Probabilidad posterior (Bayes)</Termino>: {d.posterior != null ? Number(d.posterior).toFixed(3) : "—"} · familia: {d.familia}</p>
          <p className="pista"><Termino t="Lógica difusa" />: {Object.entries(d.difusa as Record<string, number>).map(([k, v]) => `${k} ${v.toFixed(2)}`).join(" · ")}</p>
          <ol className="trace">{(d.reglas as string[]).map((t, k) => <li key={k}>{t}</li>)}</ol></Tecnico></>}
      {p.n === 6 && <><Medidor valor={d.prioridad} etiqueta="Prioridad" /><p className="pista">Lugar {d.posicion} de {d.total}</p></>}
    </section>
  );
}

// Una fila por pregunta: el modelo elegido con validación, su medida en prueba y la línea base para comparar.
const TAREAS = [
  { tarea: "vision", pregunta: "¿Real o defecto? (ZTF)", medida: "AUC" },
  { tarea: "vision_rubin", pregunta: "¿Real o defecto? (Rubin)", medida: "AUC" },
  { tarea: "curvas", pregunta: "¿Qué tipo de objeto es?", medida: "F1" },
  { tarea: "anomalias", pregunta: "¿Qué tan raro es?", medida: "AUC" },
];
const enPrueba = (m: Modelo) => {
  const v = m.metricas.auc_roc ?? m.metricas.auc ?? m.metricas.f1_macro;
  return typeof v === "number" ? v.toFixed(3) : "—";
};

/** «Los modelos»: métricas en una tabla corta y dónde se fija la red (Grad-CAM). */
function Modelos() {
  const { datos: m, error } = useApi<Modelo[]>("/modelos");
  const met = useVocab()?.metricas;
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  if (!m) return null;
  return (
    <section className="glass card" aria-label="Los modelos">
      <Cabecera titulo="Los modelos" materia="VCML" />
      <p className="pista">Se eligen con datos de validación y se miden con datos de prueba que nunca vieron.</p>
      <table>
        <thead><tr><th>Pregunta</th><th>Modelo elegido</th>
          <th>Prueba{met && <Explica titulo="AUC y F1"><p><strong>AUC:</strong> {met.auc_roc}</p><p><strong>F1:</strong> {met.f1_macro}</p><p>{met.prueba}</p></Explica>}</th>
          <th>Base</th></tr></thead>
        <tbody>
          {TAREAS.map(({ tarea, pregunta, medida }) => {
            const elegido = m.find((x) => x.tarea === tarea && x.principal);
            const base = m.find((x) => x.tarea === tarea && x.linea_base);
            return elegido && (
              <tr key={tarea}><td>{pregunta}</td><td>{elegido.nombre}</td>
                <td className="mono">{medida} {enPrueba(elegido)}</td>
                <td className="mono" title={base?.nombre ?? "Adivinar al azar"}>{base ? enPrueba(base) : "0.500"}</td></tr>
            );
          })}
        </tbody>
      </table>
      <h3>Dónde se fija la red (Grad-CAM)</h3>
      <img className="figura" src="/api/v1/figuras/vision_gradcam.png" alt="Ejemplos de Grad-CAM: arriba la imagen de diferencia, abajo dónde miró la red" loading="lazy" />
      <p className="pista">Arriba, ocho casos de prueba; abajo, dónde miró la red (más claro = más atención).</p>
    </section>
  );
}
