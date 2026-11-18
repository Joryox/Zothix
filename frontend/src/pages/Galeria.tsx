import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Modal } from "../components/Modal";
import { ComoLeer, Materia } from "../components/ui";
import { useApi } from "../hooks";
import { T } from "../textos";

interface Imagen { id: string; titulo: string; archivo: string; credito: string; fecha: string; que_se_ve: string; datos: string; como_se_obtuvo: string; pagina: string; boletin: string }
interface G { licencia_general: string; relacion_con_sothix: string; imagenes: Imagen[];
  lo_que_sothix_ve: { total: number; por_clase: Record<string, number>; ejemplos: { id: number; oid: string; clase: string; prioridad: number }[] } }

export default function Galeria() {
  const { datos: g, error } = useApi<G>("/galeria");
  const reducir = useReducedMotion();
  const [i, setI] = useState(0);
  const [cerca, setCerca] = useState(false);
  const [info, setInfo] = useState<Imagen | null>(null);
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  if (!g) return <p className="muted">{T.cargando}</p>;
  const img = g.imagenes[i];
  return (
    <>
      <h1>Agujeros negros reales</h1>
      <p className="muted" style={{ maxWidth: 760 }}>Imágenes reales y verificadas del Event Horizon Telescope y de ESO. <strong>SothiX no detecta agujeros negros</strong>: aquí se muestra qué hay en el centro de los cuásares y núcleos activos que sí clasifica.</p>
      <section className="glass card galeria-escena">
        <div className={`marco ${cerca ? "cerca" : ""}`}>
          <AnimatePresence mode="wait" initial={false}>
            <motion.img key={img.id} src={`/galeria/${img.archivo}`} alt={`${img.titulo}. Crédito: ${img.credito}`}
              initial={reducir ? false : { opacity: 0, scale: 0.92 }} animate={{ opacity: 1, scale: 1 }} exit={reducir ? undefined : { opacity: 0, scale: 1.04 }} transition={{ duration: 0.5 }} />
          </AnimatePresence>
        </div>
        <div className="galeria-texto">
          <p className="pista">{i + 1} de {g.imagenes.length} · {img.fecha}</p>
          <h2>{img.titulo}</h2>
          <p><strong>Qué se ve:</strong> {img.que_se_ve}</p>
          <p>{img.datos}</p>
          <div className="fila-botones" style={{ justifyContent: "flex-start" }}>
            <button className="btn" onClick={() => { setI((i + g.imagenes.length - 1) % g.imagenes.length); setCerca(false); }}>← Anterior</button>
            <button className="btn" onClick={() => setCerca(!cerca)} aria-pressed={cerca}>{cerca ? "Alejarse" : "Acercarse"}</button>
            <button className="btn" onClick={() => setInfo(img)} aria-haspopup="dialog">¿Cómo se obtuvo?</button>
            <button className="btn primary" onClick={() => { setI((i + 1) % g.imagenes.length); setCerca(false); }}>Siguiente →</button>
          </div>
          <p className="pista">Crédito: {img.credito} · <a href={img.pagina} target="_blank" rel="noreferrer">fuente (ESO)</a> · licencia CC BY 4.0</p>
        </div>
      </section>
      <div className="miniaturas">{g.imagenes.map((x, k) => (
        <button key={x.id} className={`mini ${k === i ? "activa" : ""}`} onClick={() => { setI(k); setCerca(false); }} aria-label={x.titulo}><img src={`/galeria/${x.archivo}`} alt="" /></button>
      ))}</div>
      <section className="glass card" style={{ marginTop: 18 }}>
        <div className="cabecera"><h2>¿Y qué tiene que ver con SothiX?</h2><Materia m="VCML" /></div>
        <p>{g.relacion_con_sothix}</p>
        <p>Ahora mismo SothiX tiene <strong>{g.lo_que_sothix_ve.total}</strong> candidatos de este tipo ({Object.entries(g.lo_que_sothix_ve.por_clase).map(([k, n]) => `${n} ${k === "QSO" ? "cuásares" : k === "AGN" ? "núcleos activos" : "blazares"}`).join(", ")}). Algunos:</p>
        <ul>{g.lo_que_sothix_ve.ejemplos.map((e) => <li key={e.id}><Link to={`/candidato/${e.id}`} className="mono">{e.oid}</Link> · {e.clase}</li>)}</ul>
        <ComoLeer titulo="Lo importante">Para ZTF un cuásar es solo un punto de luz que cambia de brillo. Las imágenes de arriba requirieron un telescopio del tamaño de la Tierra; SothiX trabaja con lo que se puede medir cada noche: la curva de luz.</ComoLeer>
      </section>
      <p className="pista">{g.licencia_general}</p>
      <Modal abierto={info !== null} cerrar={() => setInfo(null)} titulo={info?.titulo ?? ""}>
        {info && <><p>{info.como_se_obtuvo}</p><p className="pista">Fuente: <a href={info.boletin} target="_blank" rel="noreferrer">boletín de prensa de ESO del {info.fecha}</a>. Crédito: {info.credito}.</p></>}
      </Modal>
    </>
  );
}
