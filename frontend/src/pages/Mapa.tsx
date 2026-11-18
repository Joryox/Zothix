import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import type { PuntoCielo } from "../api";
import { ComoLeer } from "../components/ui";
import { VistaRapida } from "../components/VistaRapida";
import { useVivo } from "../components/Vivo";
import { useApi } from "../hooks";
import { T } from "../textos";

const ALADIN = "https://aladin.cds.unistra.fr/AladinLite/api/v3/latest/aladin.js";

/** Proyección de Mollweide: todo el cielo en una elipse (ascensión recta crece hacia la izquierda). */
function mollweide(ra: number, dec: number) {
  const lon = ((((ra > 180 ? ra - 360 : ra) * Math.PI) / 180)) * -1;
  const lat = (dec * Math.PI) / 180;
  let t = lat;
  for (let i = 0; i < 12; i++) t -= (2 * t + Math.sin(2 * t) - Math.PI * Math.sin(lat)) / (2 + 2 * Math.cos(2 * t) || 1);
  return { x: ((2 * Math.SQRT2) / Math.PI) * lon * Math.cos(t), y: Math.SQRT2 * Math.sin(t) };
}

function webgl2(): boolean {
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}

export default function Mapa() {
  const { ultimoCandidato } = useVivo();
  const { datos, error } = useApi<PuntoCielo[]>(`/cielo?limite=300&v=${ultimoCandidato?.id ?? 0}`);
  const nuevoId = Number(ultimoCandidato?.datos?.id ?? -1);
  const estado = useApi<{ aladin_teselas: boolean; skyview: boolean; explicacion: string | null; credito: string }>("/cielo/estado");
  const [sel, setSel] = useState<PuntoCielo | null>(null);
  const [vista, setVista] = useState<number | null>(null);
  const [aladin, setAladin] = useState(false);
  const [aladinError, setAladinError] = useState<string | null>(null);
  const caja = useRef<HTMLDivElement>(null);
  const visor = useRef<any>(null); // eslint-disable-line @typescript-eslint/no-explicit-any
  const gl = webgl2();
  const aladinPosible = gl && !!estado.datos?.aladin_teselas;
  const porQueNo = !gl ? "Tu navegador no permite WebGL 2 (por ejemplo, por la protección contra rastreo de Brave o por la tarjeta gráfica); el visor interactivo lo necesita."
    : estado.datos && !estado.datos.aladin_teselas ? estado.datos.explicacion : null;

  useEffect(() => {
    if (!aladin || !sel) return;
    const w = window as any; // eslint-disable-line @typescript-eslint/no-explicit-any
    const mostrar = () => {
      try {
        if (!visor.current) visor.current = w.A.aladin(caja.current, { survey: "CDS/P/DSS2/color", fov: 0.25, target: `${sel.ra} ${sel.dec}`, showReticle: true });
        else visor.current.gotoRaDec(sel.ra, sel.dec);
      } catch (e) { setAladinError(`El visor falló al iniciar: ${(e as Error).message}`); }
    };
    if (w.A?.init) { w.A.init.then(mostrar); return; }
    const s = document.createElement("script");
    s.src = ALADIN; s.async = true;
    const t = setTimeout(() => setAladinError("El visor tardó demasiado en cargar (¿sin internet?)."), 15000);
    s.onload = () => { clearTimeout(t); w.A.init.then(mostrar); };
    s.onerror = () => { clearTimeout(t); setAladinError("No se pudo descargar el visor (sin internet o bloqueado por el navegador)."); };
    document.body.appendChild(s);
  }, [aladin, sel]);

  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  const W = 2 * Math.SQRT2 * 1.02, H = Math.SQRT2 * 1.02;
  const elegir = (p: PuntoCielo) => { setSel(p); setVista(p.id); };
  return (
    <>
      <h1>Mapa del cielo</h1>
      <p className="muted" style={{ maxWidth: 720 }}>Cada punto es un candidato en su posición real; los que tienen anillo están en el plan de esta noche. Da clic (o Enter) en uno para ver su vista rápida con una imagen real del cielo a su alrededor.</p>
      <section className="glass card">
        <svg className="cielo-svg" viewBox={`${-W} ${-H} ${2 * W} ${2 * H}`} role="img" aria-label="Mapa de todo el cielo con los candidatos">
          <ellipse cx="0" cy="0" rx={2 * Math.SQRT2} ry={Math.SQRT2} fill="var(--surface)" stroke="var(--border)" strokeWidth="0.01" />
          {[-60, -30, 0, 30, 60].map((d) => { const a = mollweide(180.01, d), b = mollweide(179.99, d); return <line key={d} x1={a.x} x2={b.x} y1={-a.y} y2={-b.y} stroke="var(--border)" strokeWidth="0.006" />; })}
          {[0, 60, 120, 180, 240, 300].map((ra) => <polyline key={ra} fill="none" stroke="var(--border)" strokeWidth="0.006" points={Array.from({ length: 37 }, (_, k) => { const p = mollweide(ra + 0.001, -90 + k * 5); return `${p.x},${-p.y}`; }).join(" ")} />)}
          {datos?.map((p) => { const q = mollweide(p.ra, p.dec); const r = 0.014 + p.prioridad * 0.03; return (
            <g key={p.id} onClick={() => elegir(p)} className="punto" role="button" aria-label={`${p.oid}, ${p.clase}, prioridad ${p.prioridad_frase}`} tabIndex={0} onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && elegir(p)}>
              <circle cx={q.x} cy={-q.y} r={r + 0.035} fill="transparent" />
              {p.en_plan && <circle cx={q.x} cy={-q.y} r={r + 0.025} fill="none" stroke="var(--accent)" strokeWidth="0.008" />}
              <circle className={p.id === nuevoId ? "punto-nuevo" : undefined} cx={q.x} cy={-q.y} r={r} fill="var(--accent)" opacity={0.35 + p.prioridad * 0.65} stroke={sel?.id === p.id ? "var(--text)" : "none"} strokeWidth="0.01" />
            </g>); })}
        </svg>
        <ComoLeer titulo="Cómo leer este mapa">
          Es todo el cielo aplanado en una elipse (proyección de Mollweide). Las líneas horizontales marcan la declinación (−60° a +60°) y las curvas, la ascensión recta cada 60°. Los puntos más grandes y brillantes tienen más prioridad. El mapa funciona sin internet.
        </ComoLeer>
      </section>
      {sel && (
        <section className="glass card" style={{ marginTop: 18 }}>
          <div className="cabecera"><h2 className="mono">{sel.oid}</h2><Link to={`/candidato/${sel.id}`}>Ver ficha</Link></div>
          <p className="muted">{sel.clase} · prioridad {sel.prioridad_frase.toLowerCase()} · AR {sel.ra.toFixed(3)}°, Dec {sel.dec.toFixed(3)}°</p>
          {aladinPosible ? (
            <>
              {!aladin && <button className="btn" onClick={() => setAladin(true)}>Explorar el cielo con el visor Aladin (interactivo)</button>}
              {aladin && <div ref={caja} style={{ width: "100%", height: 380, borderRadius: 12, overflow: "hidden" }} />}
              {aladinError && <p className="aviso">{aladinError}</p>}
            </>
          ) : <p className="aviso">Visor interactivo no disponible: {porQueNo ?? "comprobando…"} La vista rápida muestra una imagen real del cielo de SkyView, que no necesita WebGL.</p>}
          <p className="pista">{estado.datos?.credito} Visor: Aladin Lite (CDS, LGPL-3.0).</p>
        </section>
      )}
      <VistaRapida id={vista} cerrar={() => setVista(null)} />
    </>
  );
}
