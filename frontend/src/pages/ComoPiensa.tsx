import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import type { Candidato, Recorrido } from "../api";
import { CurvaLuz } from "../components/CurvaLuz";
import { Termino } from "../components/Termino";
import { Materia, Medidor, Tecnico } from "../components/ui";
import { useApi } from "../hooks";
import { T } from "../textos";

/** Recorrido de una alerta real. No controla el scroll: se navega con botones, flechas o deslizando. */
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
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement).tagName;
      if (todos || ["INPUT", "SELECT", "TEXTAREA"].includes(tag) || document.querySelector('[role="dialog"]')) return;
      if (e.key === "ArrowRight") { setAuto(false); ir(i + 1); }
      if (e.key === "ArrowLeft") { setAuto(false); ir(i - 1); }
      if (e.key === "End") { setAuto(false); ir(total - 1); }
      if (e.key === "Home") { setAuto(false); ir(0); }
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [i, ir, todos, total]);
  const toque = useRef<number | null>(null);
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  const paso = r && i < r.pasos.length ? r.pasos[i] : null;
  return (
    <>
      <h1>Cómo piensa SothiX</h1>
      <p className="muted" style={{ maxWidth: 720 }}>El recorrido de una alerta real, de la foto del telescopio al horario de observación. <Materia m="VCML" /> ve y aprende de los datos; <Materia m="IA" /> razona y decide.</p>
      <div className="barra-herr">
        <label className="pista" htmlFor="cand">Alerta:</label>
        <select id="cand" value={r?.candidato_id ?? ""} onChange={(e) => setQ({ c: e.target.value })}>
          {lista.datos?.map((c) => <option key={c.id} value={c.id}>{c.oid} · {c.clase.es}</option>)}
        </select>
        <button className="btn" onClick={() => setTodos(!todos)} aria-pressed={todos}>{todos ? "Ver paso a paso" : "Ver todos los pasos"}</button>
        {!todos && !reducir && <button className="btn" onClick={() => setAuto(!auto)} aria-pressed={auto}>{auto ? "Pausar" : "Reproducir"}</button>}
        {!todos && <button className="btn primary" onClick={() => { setAuto(false); ir(total - 1); }}>Saltar al resultado</button>}
      </div>
      {!r ? <p className="muted">{T.cargando}</p> : todos ? (
        <ol className="lista-pasos">{r.pasos.map((p) => <li key={p.n}><Tarjeta p={p} oid={r.oid} /></li>)}<li><Resultado r={r} /></li></ol>
      ) : (
        <>
          <nav className="indicador" aria-label="Pasos del recorrido">
            {r.pasos.map((p, k) => (
              <button key={p.n} className={`punto-paso ${k === i ? "activo" : ""} ${k < i ? "hecho" : ""} ${p.materia}`} onClick={() => { setAuto(false); ir(k); }} aria-current={k === i ? "step" : undefined} aria-label={`Paso ${p.n}: ${p.titulo}`}>{p.n}</button>
            ))}
            <button className={`punto-paso ${i === total - 1 ? "activo" : ""}`} onClick={() => { setAuto(false); ir(total - 1); }} aria-label="Resultado">✓</button>
          </nav>
          <p className="pista" aria-live="polite">{paso ? `Paso ${paso.n} de ${r.pasos.length}: ${paso.titulo}` : "Resultado"} · usa ← → o desliza</p>
          <div onTouchStart={(e) => { toque.current = e.touches[0].clientX; }}
               onTouchEnd={(e) => { if (toque.current === null) return; const dx = e.changedTouches[0].clientX - toque.current; toque.current = null; if (Math.abs(dx) > 50) { setAuto(false); ir(i + (dx < 0 ? 1 : -1)); } }}>
            <AnimatePresence mode="wait" initial={false}>
              <motion.div key={i} initial={reducir ? false : { opacity: 0, x: 16 }} animate={{ opacity: 1, x: 0 }} exit={reducir ? undefined : { opacity: 0, x: -16 }} transition={{ duration: 0.22 }}>
                {paso ? <Tarjeta p={paso} oid={r.oid} /> : <Resultado r={r} />}
              </motion.div>
            </AnimatePresence>
          </div>
          <div className="fila-botones" style={{ justifyContent: "space-between" }}>
            <button className="btn" onClick={() => { setAuto(false); ir(i - 1); }} disabled={i === 0}>← Anterior</button>
            <button className="btn primary" onClick={() => { setAuto(false); ir(i + 1); }} disabled={i === total - 1}>Siguiente →</button>
          </div>
        </>
      )}
    </>
  );
}

function Resultado({ r }: { r: Recorrido }) {
  const p6 = r.pasos.find((p) => p.n === 6), p7 = r.pasos.find((p) => p.n === 7);
  return (
    <section className="glass card">
      <div className="cabecera"><h2>Resultado</h2><Materia m="IA" /></div>
      <p style={{ fontSize: "1.05rem" }}><strong>{r.oid}</strong> · {r.clase.es}</p>
      <p>{p6?.texto}</p><p>{p7?.texto}</p>
      <Link className="btn" to={`/candidato/${r.candidato_id}`} style={{ textDecoration: "none" }}>Ver la ficha completa</Link>
    </section>
  );
}

function Tarjeta({ p, oid }: { p: Recorrido["pasos"][number]; oid: string }) {
  const d = p.datos as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
  return (
    <section className="glass card">
      <div className="cabecera"><h2>{p.n}. {p.titulo}</h2><Materia m={p.materia} /></div>
      <p>{p.texto}</p>
      {p.n === 1 && <div className="vista-imgs">{(d.recortes as { tipo: string; nombre: string; detalle: string }[]).map((x) => (
        <figure key={x.tipo}><img src={`/api/v1/objetos/${oid}/recorte/${x.tipo}.png`} alt={x.nombre} loading="lazy" /><figcaption className="pista"><strong>{x.nombre}</strong><br />{x.detalle}</figcaption></figure>))}</div>}
      {p.n === 2 && <div className="vista-imgs"><figure><img src={d.gradcam} alt="Mapa de calor Grad-CAM" loading="lazy" /><figcaption className="pista"><Termino t="Grad-CAM" />: lo más claro es donde miró la red</figcaption></figure>
        <div><div className="pista">Probabilidad de ser real</div><Medidor valor={d.p_real} etiqueta="Probabilidad de ser real" /><strong>{(d.p_real * 100).toFixed(0)} %</strong></div></div>}
      {p.n === 3 && <>{d.curva?.length > 1 && <CurvaLuz datos={d.curva} />}<ul>{(d.descripcion as string[]).map((t, k) => <li key={k}>{t}</li>)}</ul></>}
      {p.n === 4 && d.anomalia != null && <><div className="pista">Rareza (0 = común, 1 = muy rara)</div><Medidor valor={d.anomalia} etiqueta="Rareza" /></>}
      {p.n === 5 && <><ul className="frases">{(d.frases as string[]).map((f, k) => <li key={k}>{f}</li>)}</ul>
        <Tecnico><p className="pista"><Termino t="Bayes">Probabilidad posterior (Bayes)</Termino>: {d.posterior != null ? Number(d.posterior).toFixed(3) : "—"} · familia: {d.familia}</p>
          <p className="pista"><Termino t="Lógica difusa" />: {Object.entries(d.difusa as Record<string, number>).map(([k, v]) => `${k} ${v.toFixed(2)}`).join(" · ")}</p>
          <ol className="trace">{(d.reglas as string[]).map((t, k) => <li key={k}>{t}</li>)}</ol></Tecnico></>}
      {p.n === 6 && <><Medidor valor={d.prioridad} etiqueta="Prioridad" /><div className="pista">Lugar {d.posicion} de {d.total}</div></>}
    </section>
  );
}
