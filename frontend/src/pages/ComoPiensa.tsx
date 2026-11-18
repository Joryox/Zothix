import { motion, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import type { Candidato, Recorrido } from "../api";
import { CurvaLuz } from "../components/CurvaLuz";
import { Materia, Medidor, Tecnico } from "../components/ui";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function ComoPiensa() {
  const [q, setQ] = useSearchParams();
  const lista = useApi<Candidato[]>("/candidatos?limite=10");
  const cid = q.get("c");
  const { datos: r, error } = useApi<Recorrido>(cid ? `/recorrido/${cid}` : "/recorrido");
  const reducir = useReducedMotion();
  const [activo, setActivo] = useState(0);
  const [auto, setAuto] = useState(false);
  useEffect(() => {
    if (!auto || reducir || !r) return;
    const t = setInterval(() => setActivo((a) => (a + 1) % r.pasos.length), 2800);
    return () => clearInterval(t);
  }, [auto, reducir, r]);
  useEffect(() => { if (auto) document.getElementById(`paso-${activo}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); }, [activo, auto]);
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  return (
    <>
      <h1>Cómo piensa SothiX</h1>
      <p className="muted" style={{ maxWidth: 720 }}>El recorrido completo de una alerta real, de la foto del telescopio al horario de observación. Cada paso dice a qué materia pertenece: <Materia m="VCML" /> ve y aprende de los datos; <Materia m="IA" /> razona y decide.</p>
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center", margin: "12px 0 24px" }}>
        <label className="pista" htmlFor="cand">Alerta:</label>
        <select id="cand" value={r?.candidato_id ?? ""} onChange={(e) => { setQ({ c: e.target.value }); setActivo(0); }}>
          {lista.datos?.map((c) => <option key={c.id} value={c.id}>{c.oid} · {c.clase.es}</option>)}
        </select>
        {!reducir && <button className="btn" onClick={() => setAuto(!auto)} aria-pressed={auto}>{auto ? "Pausar recorrido" : "Reproducir recorrido"}</button>}
        {r && <Link to={`/candidato/${r.candidato_id}`}>Ver ficha completa</Link>}
      </div>
      {!r ? <p className="muted">{T.cargando}</p> : (
        <div style={{ display: "grid", gap: 18 }}>
          {r.pasos.map((p, i) => (
            <motion.section id={`paso-${i}`} key={p.n} className="paso" initial={reducir ? false : { opacity: 0, y: 28 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-60px" }} transition={{ duration: 0.5, delay: 0.05 }} onMouseEnter={() => setActivo(i)}>
              <div style={{ position: "relative" }}><div className={`num ${i === activo ? "activo" : ""}`}>{p.n}</div>{i < r.pasos.length - 1 && <span className="linea-pasos" />}</div>
              <div className="glass card" style={{ outline: i === activo ? "1px solid var(--accent)" : "none" }}>
                <div className="cabecera"><h2>{p.titulo}</h2><Materia m={p.materia} /></div>
                <p>{p.texto}</p>
                <Visual p={p} oid={r.oid} />
              </div>
            </motion.section>
          ))}
        </div>
      )}
    </>
  );
}

function Visual({ p, oid }: { p: Recorrido["pasos"][number]; oid: string }) {
  const d = p.datos as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
  if (p.n === 1) return (
    <div className="stamps">{(d.recortes as { tipo: string; nombre: string; detalle: string }[]).map((x) => (
      <figure className="glass stamp" key={x.tipo} style={{ margin: 0 }}><img src={`/api/v1/objetos/${oid}/recorte/${x.tipo}.png`} alt={x.nombre} /><figcaption className="pista" style={{ marginTop: 6 }}><strong>{x.nombre}</strong><br />{x.detalle}</figcaption></figure>
    ))}</div>);
  if (p.n === 2) return (
    <div className="grid" style={{ gridTemplateColumns: "minmax(0,220px) 1fr", alignItems: "center" }}>
      <img src={d.gradcam} alt="Mapa de calor Grad-CAM" style={{ width: "100%", borderRadius: 10, imageRendering: "pixelated" }} />
      <div><div className="pista">Probabilidad de ser real</div><Medidor valor={d.p_real} etiqueta="Probabilidad de ser real" /><strong>{(d.p_real * 100).toFixed(0)} %</strong></div>
    </div>);
  if (p.n === 3) return (<>{d.curva?.length > 1 && <CurvaLuz datos={d.curva} />}<ul>{(d.descripcion as string[]).map((t, i) => <li key={i}>{t}</li>)}</ul></>);
  if (p.n === 4) return d.anomalia == null ? null : (<><div className="pista">Rareza de la curva (0 = común, 1 = muy rara)</div><Medidor valor={d.anomalia} etiqueta="Rareza" /></>);
  if (p.n === 5) return (
    <>
      <ul className="frases">{(d.frases as string[]).map((f, i) => <li key={i}>{f}</li>)}</ul>
      <Tecnico>
        <p className="pista">Probabilidad posterior (Bayes): {d.posterior != null ? Number(d.posterior).toFixed(3) : "—"} · Familia en la red semántica: {d.familia}</p>
        <p className="pista">Lógica difusa (grado de 0 a 1): {Object.entries(d.difusa as Record<string, number>).map(([k, v]) => `${k} ${v.toFixed(2)}`).join(" · ")}</p>
        <ol className="trace">{(d.reglas as string[]).map((t, i) => <li key={i}>{t}</li>)}</ol>
      </Tecnico>
    </>);
  if (p.n === 6) return (<><Medidor valor={d.prioridad} etiqueta="Prioridad" /><div className="pista">Lugar {d.posicion} de {d.total}</div></>);
  return null;
}
