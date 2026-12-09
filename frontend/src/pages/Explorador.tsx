import { useReducedMotion } from "framer-motion";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import type { Detalle, Observatorio, PuntoCielo } from "../api";
import { LeyendaCielo, useImagenCielo } from "../components/EstadoLocal";
import { Materia } from "../components/ui";
import { useVivo } from "../components/Vivo";
import { useApi } from "../hooks";

interface Base { lineas: [number, number][][]; nombres: { n: string; ra: number; dec: number; r: string }[]; estrellas: [number, number, number, number][] }
interface Noche {
  nombre: string; momento: string; fase: string; sol_alt: number; cenit: { ra: number; dec: number };
  luna: { ra: number; dec: number; alt: number; az: number; iluminacion: number };
  candidatos: (PuntoCielo & { alt: number; az: number; sep_luna: number; sobre_horizonte: boolean; observable: boolean })[];
  sobre_horizonte: number; observables: number; criterio: { altitud_min: number; separacion_luna_min: number };
  lugar: { lat: number; lon: number };
}
const R = Math.PI / 180;

/** Proyección ortográfica centrada en (ra0, dec0): devuelve [x, y] en unidades de esfera o null si está detrás. */
export function proyectar(ra: number, dec: number, ra0: number, dec0: number): [number, number] | null {
  const d = dec * R, d0 = dec0 * R, h = (ra - ra0) * R;
  const cosc = Math.sin(d0) * Math.sin(d) + Math.cos(d0) * Math.cos(d) * Math.cos(h);
  if (cosc < 0) return null;
  return [-Math.cos(d) * Math.sin(h), Math.cos(d0) * Math.sin(d) - Math.sin(d0) * Math.cos(d) * Math.cos(h)];
}

/** Dirección horizontal (azimut, altura 0) → coordenadas ecuatoriales, para marcar N, E, S y O. */
export function horizonteARaDec(az: number, lat: number, lst: number): [number, number] {
  const a = az * R, f = lat * R;
  const dec = Math.asin(Math.cos(f) * Math.cos(a));
  const ha = Math.atan2(-Math.sin(a), -Math.sin(f) * Math.cos(a)) / R;
  return [((lst - ha) % 360 + 360) % 360, dec / R];
}

const color = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

export default function Explorador() {
  const reducir = useReducedMotion();
  const { ultimoCandidato } = useVivo();
  const puntos = useApi<PuntoCielo[]>(`/cielo?limite=300&v=${ultimoCandidato?.id ?? 0}`);
  const obs = useApi<Observatorio[]>("/observatorios");
  const [base, setBase] = useState<Base | null>(null);
  const [vista, setVista] = useState({ ra: 120, dec: 20, fov: 100 });
  const [sel, setSel] = useState<PuntoCielo | null>(null);
  const [noche, setNoche] = useState<Noche | null>(null);
  const [msgNoche, setMsgNoche] = useState("");
  const [constel, setConstel] = useState(true);
  const lienzo = useRef<HTMLCanvasElement>(null);
  const arrastre = useRef<{ x: number; y: number; ra: number; dec: number } | null>(null);
  const toques = useRef(new Map<number, { x: number; y: number }>());
  const pellizco = useRef<number | null>(null);
  const anim = useRef(0);
  const imgCielo = useRef<{ id: number; img: HTMLImageElement } | null>(null);
  const detalle = useApi<Detalle>(sel ? `/candidatos/${sel.id}` : null);

  useEffect(() => { fetch("/datos/cielo_base.json").then((r) => r.json()).then(setBase).catch(() => setBase(null)); }, []);
  // Una sola descarga (como blob, para leer X-Fuente) sirve al panel lateral y a la esfera.
  const cielo = useImagenCielo(sel ? sel.ra : null, sel ? sel.dec : null);
  useEffect(() => {
    if (!sel || !cielo.img) return;
    const img = new Image();
    img.onload = () => { imgCielo.current = { id: sel.id, img }; dibujar(); };
    img.src = cielo.img.url;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sel, cielo.img]);

  const visibles = useMemo(() => {
    if (!noche) return puntos.datos ?? [];
    const m = new Map(noche.candidatos.map((c) => [c.id, c]));
    return (puntos.datos ?? []).filter((p) => m.get(p.id)?.sobre_horizonte);
  }, [puntos.datos, noche]);

  const dibujar = useCallback(() => {
    const c = lienzo.current;
    if (!c) return;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = c.clientWidth, H = c.clientHeight;
    if (c.width !== W * dpr) { c.width = W * dpr; c.height = H * dpr; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const radio = Math.min(W, H) / 2 * 0.95;
    const escala = radio / Math.sin(Math.min(vista.fov, 179) / 2 * R);
    const cx = W / 2, cy = H / 2;
    const P = (ra: number, dec: number) => { const p = proyectar(ra, dec, vista.ra, vista.dec); return p ? [cx + p[0] * escala, cy - p[1] * escala] as const : null; };
    const fondo = color("--bg"), texto = color("--text"), tenue = color("--text-muted"), acento = color("--accent"), borde = color("--border");
    ctx.fillStyle = fondo; ctx.fillRect(0, 0, W, H);
    const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) / 1.2);
    g.addColorStop(0, color("--surface-strong") || "rgba(255,255,255,.06)"); g.addColorStop(1, "transparent");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // cuadrícula ecuatorial
    ctx.strokeStyle = borde; ctx.lineWidth = 0.6;
    for (let dec = -60; dec <= 60; dec += 30) { ctx.beginPath(); let a = false; for (let ra = 0; ra <= 360; ra += 3) { const p = P(ra, dec); if (p) { if (a) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); a = true; } else a = false; } ctx.stroke(); }
    for (let ra = 0; ra < 360; ra += 30) { ctx.beginPath(); let a = false; for (let dec = -88; dec <= 88; dec += 3) { const p = P(ra, dec); if (p) { if (a) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); a = true; } else a = false; } ctx.stroke(); }
    if (base) {
      if (constel) {
        ctx.strokeStyle = acento; ctx.globalAlpha = 0.35; ctx.lineWidth = 1;
        for (const l of base.lineas) { ctx.beginPath(); let a = false; for (const [ra, dec] of l) { const p = P(ra, dec); if (p) { if (a) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); a = true; } else a = false; } ctx.stroke(); }
        ctx.globalAlpha = 1;
        if (vista.fov < 140) { ctx.fillStyle = tenue; ctx.font = "11px Inter, sans-serif"; ctx.textAlign = "center"; for (const n of base.nombres) { const p = P(n.ra, n.dec); if (p) ctx.fillText(n.n, p[0], p[1]); } }
      }
      ctx.fillStyle = texto;
      for (const [ra, dec, mag] of base.estrellas) { const p = P(ra, dec); if (!p) continue; const r = Math.max(0.4, (5.6 - mag) * 0.55) * Math.min(2.2, 60 / vista.fov + 0.6); ctx.globalAlpha = Math.min(1, 0.35 + (5 - mag) * 0.15); ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, 7); ctx.fill(); }
      ctx.globalAlpha = 1;
    }
    // horizonte y puntos cardinales en «esta noche»
    if (noche) {
      const lst = noche.cenit.ra, lat = noche.lugar.lat;
      ctx.strokeStyle = color("--warn"); ctx.lineWidth = 1.5; ctx.beginPath(); let a = false;
      for (let az = 0; az <= 360; az += 2) { const [ra, dec] = horizonteARaDec(az, lat, lst); const p = P(ra, dec); if (p) { if (a) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); a = true; } else a = false; }
      ctx.stroke();
      ctx.fillStyle = color("--warn"); ctx.font = "600 13px Inter, sans-serif"; ctx.textAlign = "center";
      for (const [az, t] of [[0, "N"], [90, "E"], [180, "S"], [270, "O"]] as const) { const [ra, dec] = horizonteARaDec(az, lat, lst); const p = P(ra, dec); if (p) ctx.fillText(t, p[0], p[1] - 6); }
      const pl = P(noche.luna.ra, noche.luna.dec);
      if (pl) { ctx.fillStyle = "#e8e6df"; ctx.beginPath(); ctx.arc(pl[0], pl[1], 9, 0, 7); ctx.fill(); ctx.fillStyle = tenue; ctx.fillText(`Luna (${Math.round(noche.luna.iluminacion * 100)} %)`, pl[0], pl[1] + 22); }
    }
    // imagen real del cielo alrededor del candidato elegido (cuando el acercamiento lo permite)
    if (sel && imgCielo.current?.id === sel.id) {
      const p = P(sel.ra, sel.dec); const lado = escala * Math.sin(0.1 * R);
      if (p && lado > 70) { ctx.globalAlpha = Math.min(1, (lado - 70) / 80); ctx.drawImage(imgCielo.current.img, p[0] - lado / 2, p[1] - lado / 2, lado, lado); ctx.globalAlpha = 1; ctx.strokeStyle = acento; ctx.strokeRect(p[0] - lado / 2, p[1] - lado / 2, lado, lado); }
    }
    const obsMap = new Map(noche?.candidatos.map((x) => [x.id, x]) ?? []);
    for (const q of visibles) {
      const p = P(q.ra, q.dec); if (!p) continue;
      const r = 3 + q.prioridad * 5; const o = obsMap.get(q.id);
      ctx.globalAlpha = noche && !o?.observable ? 0.35 : 0.9; ctx.beginPath();
      if (q.survey === "Rubin") { ctx.fillStyle = color("--vcml"); ctx.moveTo(p[0], p[1] - r * 1.25); ctx.lineTo(p[0] + r * 1.25, p[1]); ctx.lineTo(p[0], p[1] + r * 1.25); ctx.lineTo(p[0] - r * 1.25, p[1]); ctx.closePath(); }
      else { ctx.fillStyle = acento; ctx.arc(p[0], p[1], r, 0, 7); }
      ctx.fill(); ctx.globalAlpha = 1;
      if (q.en_plan || o?.observable) { ctx.strokeStyle = acento; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(p[0], p[1], r + 4, 0, 7); ctx.stroke(); }
      if (sel?.id === q.id) { ctx.strokeStyle = texto; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(p[0], p[1], r + 8, 0, 7); ctx.stroke(); ctx.fillStyle = texto; ctx.font = "600 12px Inter, sans-serif"; ctx.textAlign = "left"; ctx.fillText(q.oid, p[0] + r + 10, p[1] + 4); }
    }
  }, [vista, base, constel, noche, visibles, sel]);

  useEffect(() => { dibujar(); }, [dibujar]);
  // La rueda acerca/aleja solo sobre la esfera (no bloquea el scroll del resto de la página).
  useEffect(() => {
    const c = lienzo.current; if (!c) return;
    const f = (e: WheelEvent) => { e.preventDefault(); setVista((v) => ({ ...v, fov: Math.max(0.15, Math.min(179, v.fov * (e.deltaY > 0 ? 1.15 : 1 / 1.15))) })); };
    c.addEventListener("wheel", f, { passive: false });
    return () => c.removeEventListener("wheel", f);
  }, []);
  useEffect(() => { const f = () => dibujar(); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, [dibujar]);

  /** «Volar hasta»: se aleja, gira y se acerca. Con «reducir movimiento», salta directo. */
  const volar = useCallback((ra: number, dec: number, fovFinal = 2) => {
    cancelAnimationFrame(anim.current);
    if (reducir) { setVista({ ra, dec, fov: fovFinal }); return; }
    const ini = { ...vista }, t0 = performance.now(), dur = 1600;
    let dra = ra - ini.ra; if (dra > 180) dra -= 360; if (dra < -180) dra += 360;
    const paso = (t: number) => {
      const k = Math.min(1, (t - t0) / dur), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      const alto = Math.max(ini.fov, 70);
      const fov = k < 0.5 ? ini.fov + (alto - ini.fov) * (k * 2) : alto + (fovFinal - alto) * ((k - 0.5) * 2);
      setVista({ ra: (ini.ra + dra * e + 360) % 360, dec: ini.dec + (dec - ini.dec) * e, fov: Math.max(0.15, fov) });
      if (k < 1) anim.current = requestAnimationFrame(paso);
    };
    anim.current = requestAnimationFrame(paso);
  }, [vista, reducir]);

  const elegir = (p: PuntoCielo) => { setSel(p); volar(p.ra, p.dec, 0.6); };
  const tocarEn = (x: number, y: number) => {
    const c = lienzo.current!; const W = c.clientWidth, H = c.clientHeight; const radio = Math.min(W, H) / 2 * 0.95;
    const escala = radio / Math.sin(Math.min(vista.fov, 179) / 2 * R);
    let mejor: PuntoCielo | null = null, dmin = 16;
    for (const q of visibles) { const p = proyectar(q.ra, q.dec, vista.ra, vista.dec); if (!p) continue; const d = Math.hypot(W / 2 + p[0] * escala - x, H / 2 - p[1] * escala - y); if (d < dmin) { dmin = d; mejor = q; } }
    if (mejor) elegir(mejor);
  };
  const mover = (dx: number, dy: number) => {
    const c = lienzo.current!; const grados = vista.fov / Math.min(c.clientWidth, c.clientHeight);
    setVista((v) => ({ ra: ((v.ra + dx * grados / Math.max(0.2, Math.cos(v.dec * R))) % 360 + 360) % 360, dec: Math.max(-89, Math.min(89, v.dec + dy * grados)), fov: v.fov }));
  };
  const zoom = (f: number) => setVista((v) => ({ ...v, fov: Math.max(0.15, Math.min(179, v.fov * f)) }));

  const cargarNoche = async (q: string) => {
    setMsgNoche("Calculando el cielo de este momento…");
    try {
      const r = await fetch(`/api/v1/cielo/noche?${q}`); if (!r.ok) throw new Error(String(r.status));
      const n = (await r.json()) as Noche; setNoche(n); setMsgNoche(""); volar(n.cenit.ra, n.cenit.dec, 178);
    } catch { setMsgNoche("No se pudo calcular el cielo de esta noche."); }
  };
  const miUbicacion = () => {
    if (!navigator.geolocation) { setMsgNoche("Tu navegador no permite conocer la ubicación."); return; }
    setMsgNoche("Pidiendo permiso para usar tu ubicación…");
    navigator.geolocation.getCurrentPosition((p) => cargarNoche(`lat=${p.coords.latitude.toFixed(4)}&lon=${p.coords.longitude.toFixed(4)}&elev=${Math.round(p.coords.altitude ?? 0)}`),
      () => setMsgNoche("No diste permiso de ubicación (o no está disponible). Elige un observatorio."), { timeout: 15000 });
  };

  return (
    <div className="explorador">
      <canvas ref={lienzo} className="esfera" tabIndex={0} aria-label="Esfera celeste interactiva: arrastra para mover, rueda o pellizco para acercar, flechas y + − con el teclado"
        onPointerDown={(e) => { (e.target as HTMLElement).setPointerCapture(e.pointerId); toques.current.set(e.pointerId, { x: e.clientX, y: e.clientY }); arrastre.current = { x: e.clientX, y: e.clientY, ra: vista.ra, dec: vista.dec }; cancelAnimationFrame(anim.current); }}
        onPointerMove={(e) => {
          if (!toques.current.has(e.pointerId)) return;
          const prev = toques.current.get(e.pointerId)!; toques.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
          if (toques.current.size === 2) { const [a, b] = [...toques.current.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y); if (pellizco.current) zoom(pellizco.current / d); pellizco.current = d; return; }
          mover(e.clientX - prev.x, e.clientY - prev.y);
        }}
        onPointerUp={(e) => { const a = arrastre.current; toques.current.delete(e.pointerId); pellizco.current = null; if (a && Math.hypot(e.clientX - a.x, e.clientY - a.y) < 5) { const r = (e.target as HTMLElement).getBoundingClientRect(); tocarEn(e.clientX - r.left, e.clientY - r.top); } arrastre.current = null; }}
        onKeyDown={(e) => { const k: Record<string, () => void> = { ArrowLeft: () => mover(-40, 0), ArrowRight: () => mover(40, 0), ArrowUp: () => mover(0, 40), ArrowDown: () => mover(0, -40), "+": () => zoom(1 / 1.3), "=": () => zoom(1 / 1.3), "-": () => zoom(1.3) }; if (k[e.key]) { e.preventDefault(); k[e.key](); } }} />
      <div className="explorador-barra glass">
        <strong>Explorador del cielo</strong>
        <button className="btn" onClick={() => zoom(1 / 1.4)} aria-label="Acercar">+</button>
        <button className="btn" onClick={() => zoom(1.4)} aria-label="Alejar">−</button>
        <button className="btn" onClick={() => setConstel(!constel)} aria-pressed={constel}>Constelaciones</button>
        <select aria-label="Volar hasta un candidato" value="" onChange={(e) => { const p = puntos.datos?.find((x) => x.id === Number(e.target.value)); if (p) elegir(p); }}>
          <option value="">Volar hasta…</option>
          {(puntos.datos ?? []).slice(0, 25).map((p) => <option key={p.id} value={p.id}>{p.oid} · {p.clase}</option>)}
        </select>
        <span className="pista">Campo: {vista.fov.toFixed(vista.fov < 2 ? 2 : 0)}°</span>
      </div>
      <aside className="explorador-lado glass" aria-label="Información">
        <h2>El cielo de esta noche</h2>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {obs.datos?.map((o) => <button key={o.id} className="btn" onClick={() => cargarNoche(`observatorio_id=${o.id}`)}>{o.nombre.includes("Pedro") ? "San Pedro Mártir" : "Cananea"}</button>)}
          <button className="btn" onClick={miUbicacion}>Mi ubicación</button>
          {noche && <button className="btn" onClick={() => setNoche(null)}>Todo el cielo</button>}
        </div>
        {msgNoche && <p className="pista" role="status">{msgNoche}</p>}
        {noche && (
          <div className="pista" style={{ marginTop: 8 }}>
            <p><strong>{noche.nombre}</strong> · {new Date(noche.momento).toLocaleString("es-MX")} · {noche.fase} (Sol a {noche.sol_alt}°).</p>
            <p>Luna: {noche.luna.alt > 0 ? `sobre el horizonte a ${noche.luna.alt}°` : "bajo el horizonte"}, {Math.round(noche.luna.iluminacion * 100)} % iluminada.</p>
            <p>{noche.sobre_horizonte} candidatos sobre el horizonte; <strong>{noche.observables} observables ahora</strong> (a más de {noche.criterio.altitud_min}° y lejos de la Luna, con noche cerrada). La línea amarilla es el horizonte.</p>
            <ol className="lista-obs">{noche.candidatos.filter((c) => c.observable).slice(0, 8).map((c) => <li key={c.id}><button className="fila-boton" onClick={() => elegir(c)}>{c.oid} · {c.clase} · {c.alt}°</button></li>)}</ol>
          </div>
        )}
        {sel && (
          <div style={{ marginTop: 12 }}>
            <h2 className="mono" style={{ fontSize: "1.1rem" }}>{sel.oid}</h2>
            {detalle.datos ? (
              <>
                <p><span className="chip">{detalle.datos.clase.es}</span> {detalle.datos.clase.que_es}</p>
                <p>{detalle.datos.resumen}</p>
                {cielo.img ? <img src={cielo.img.url} alt={cielo.img.fuente === "recorte" ? "Recorte de ciencia guardado del telescopio" : "Cielo real alrededor del candidato (DSS2)"} style={{ width: "100%", borderRadius: 10 }} />
                  : <p className="pista">{cielo.error ? "Imagen del cielo no disponible ahora (la fuente no respondió)." : "Cargando el cielo…"}</p>}
                <p className="pista"><LeyendaCielo fuente={cielo.img?.fuente} enlinea="Cielo real (6′ de lado): DSS2 vía SkyView." /> Acércate más para verlo sobre la esfera. <Materia m="IA" /></p>
                <Link className="btn primary" to={`/candidato/${sel.id}`} style={{ textDecoration: "none" }}>Ficha completa</Link>
              </>
            ) : <p className="pista">Cargando…</p>}
          </div>
        )}
        {!sel && !noche && <p className="pista">Arrastra para moverte, usa la rueda o pellizca para acercarte y toca un candidato para verlo: círculos azules = ZTF, rombos verdes = Rubin. Estrellas y constelaciones: d3-celestial (BSD-3). Posiciones de los candidatos: ALeRCE (ZTF y Rubin).</p>}
      </aside>
    </div>
  );
}
