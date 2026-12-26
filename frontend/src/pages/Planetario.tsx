import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { Lugar } from "../api";
import { Titulo } from "../components/ui";
import { useApi } from "../hooks";
import { direccion, useSensores } from "../sensores";

interface EstrellaCat { hip: number; ra: number; dec: number; magnitud: number; color_bv: number; nombre: string | null; constelacion: string }
interface ConstCat { abreviatura: string; nombre: string; ra_etiqueta: number; dec_etiqueta: number; rango: number }
interface Catalogo { estrellas: EstrellaCat[]; constelaciones: ConstCat[]; lineas: [string, number, number][] }
interface Cuerpo { nombre: string; alt: number; az: number; magnitud?: number; iluminacion?: number; fase_lunar?: string; sobre_horizonte?: boolean }
/** Respuesta de GET /cielo: el Sol, la Luna y los planetas, y la matriz que pasa del marco del lugar (este, norte,
 *  arriba) al del cielo. Con ella el navegador calcula la altura y el azimut de cada estrella del catálogo. */
interface CieloAhora { momento: string; fase: string | null; fase_clave: string | null; sol: Cuerpo; luna: Cuerpo; planetas: Cuerpo[]; local_a_cielo: number[][] }

type V3 = [number, number, number];
const R = Math.PI / 180;
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const deRaDec = (ra: number, dec: number): V3 => [Math.cos(dec * R) * Math.cos(ra * R), Math.cos(dec * R) * Math.sin(ra * R), Math.sin(dec * R)];
/** Del cielo al lugar: l = Mᵀ·s (M tiene como columnas el este, el norte y el «arriba» del lugar). */
const aLocal = (M: number[][], s: V3): V3 => [
  M[0][0] * s[0] + M[1][0] * s[1] + M[2][0] * s[2], M[0][1] * s[0] + M[1][1] * s[1] + M[2][1] * s[2], M[0][2] * s[0] + M[1][2] * s[1] + M[2][2] * s[2]];
const deAltAz = (alt: number, az: number): V3 => [Math.sin(az * R) * Math.cos(alt * R), Math.cos(az * R) * Math.cos(alt * R), Math.sin(alt * R)];
const colorBV = (bv: number) => (bv < 0 ? "#b5d0ff" : bv < 0.4 ? "#f4f7ff" : bv < 0.8 ? "#fff3d1" : bv < 1.3 ? "#ffd9a8" : "#ffbb88");
const CARDINALES: [number, string][] = [[0, "N"], [45, "NE"], [90, "E"], [135, "SE"], [180, "S"], [225, "SO"], [270, "O"], [315, "NO"]];
const COLOR_PLANETA: Record<string, string> = { Mercurio: "#c9b79c", Venus: "#fff1c4", Marte: "#ff8a5c", Júpiter: "#f2d4a6", Saturno: "#e8d08a", Urano: "#a8e3f0", Neptuno: "#7fa6ff" };

/** «AAAA-MM-DDThh:mm» más h horas, sin pasar por la zona del navegador. */
function sumarHoras(local: string, h: number) {
  const m = local.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/);
  if (!m) return local;
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4] + h, +m[5]));
  return d.toISOString().slice(0, 16);
}

/** /planetario?fecha=2026-12-28T21:00 abre el cielo de ese momento (hora del lugar); sin fecha, el de ahora. */
function deLaDireccion(): string | null {
  const f = new URLSearchParams(window.location.search).get("fecha");
  return f && /^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(f) ? f : null;
}

export default function Planetario() {
  const lugares = useApi<Lugar[]>("/lugares");
  const catalogo = useApi<Catalogo>("/catalogo?magnitud=5.5");
  const sens = useSensores();
  const [lugar, setLugar] = useState("tesh");
  const [gps, setGps] = useState<{ lat: number; lon: number } | null>(null);
  const [fecha, setFecha] = useState<string | null>(deLaDireccion);      // null = ahora
  const [cielo, setCielo] = useState<CieloAhora | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [vista, setVista] = useState({ az: 135, alt: 35, campo: 100 });
  const [conSensores, setConSensores] = useState(false);
  const [nombres, setNombres] = useState(true);
  const lienzo = useRef<HTMLCanvasElement>(null);
  const toques = useRef(new Map<number, { x: number; y: number }>());
  const pellizco = useRef<number | null>(null);

  const sitio = useMemo(() => {
    if (lugar === "gps" && gps) return { ...gps, zona: Intl.DateTimeFormat().resolvedOptions().timeZone, nombre: "Mi ubicación" };
    const l = lugares.datos?.find((x) => x.id === lugar) ?? lugares.datos?.[0];
    return l ? { lat: l.lat, lon: l.lon, zona: l.zona, nombre: l.nombre } : null;
  }, [lugar, gps, lugares.datos]);

  useEffect(() => {
    if (!sitio) return;
    const q = new URLSearchParams({ lat: String(sitio.lat), lon: String(sitio.lon), zona: sitio.zona });
    if (fecha) q.set("fecha", fecha);
    let vivo = true;
    fetch(`/api/v1/cielo?${q}`).then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((c: CieloAhora) => { if (vivo) { setCielo(c); setError(null); } })
      .catch(() => vivo && setError("No se pudo calcular el cielo de ese momento."));
    return () => { vivo = false; };
  }, [sitio, fecha]);

  // Cada estrella pasa a altura y azimut del lugar (vector este, norte, arriba) una sola vez por momento.
  const locales = useMemo(() => {
    if (!cielo || !catalogo.datos) return null;
    const M = cielo.local_a_cielo;
    const porHip = new Map<number, V3>();
    const estrellas = catalogo.datos.estrellas.map((e) => { const l = aLocal(M, deRaDec(e.ra, e.dec)); porHip.set(e.hip, l); return { e, l }; });
    const etiquetas = catalogo.datos.constelaciones.map((c) => ({ c, l: aLocal(M, deRaDec(c.ra_etiqueta, c.dec_etiqueta)) }));
    return { estrellas, etiquetas, porHip };
  }, [cielo, catalogo.datos]);

  useEffect(() => {
    if (conSensores && sens.rumbo != null && sens.altura != null) setVista((v) => ({ ...v, az: sens.rumbo as number, alt: sens.altura as number }));
  }, [conSensores, sens.rumbo, sens.altura]);

  const dibujar = useCallback(() => {
    const c = lienzo.current;
    const ctx = c?.getContext("2d");
    if (!c || !ctx) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = c.clientWidth, H = c.clientHeight;
    if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const fase = cielo?.fase_clave ?? "noche";
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, fase === "dia" ? "#2a5d8f" : fase === "crepusculo" ? "#10213b" : "#03050a");
    g.addColorStop(1, fase === "dia" ? "#7fb0dc" : fase === "crepusculo" ? "#3a3550" : "#0a1220");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    if (!locales || !cielo) return;
    // Proyección estereográfica centrada en la dirección a la que se mira (conserva las formas, como Stellarium).
    const d = deAltAz(vista.alt, vista.az);
    const der: V3 = [Math.cos(vista.az * R), -Math.sin(vista.az * R), 0];
    const arr = cross(der, d);
    const escala = W / 2 / (2 * Math.tan((vista.campo * R) / 4));
    const cx = W / 2, cy = H / 2;
    const P = (l: V3, limite = -0.3): [number, number] | null => {
      const z = dot(l, d);
      if (z < limite) return null;
      const k = 2 / (1 + Math.max(z, -0.9999));
      return [cx + k * dot(l, der) * escala, cy - k * dot(l, arr) * escala];
    };
    const zoom = Math.min(2.4, Math.max(0.8, 90 / vista.campo));
    // Líneas de las constelaciones
    ctx.strokeStyle = "rgba(108, 184, 240, 0.55)"; ctx.lineWidth = 1;
    ctx.beginPath();
    for (const [, a, b] of catalogo.datos?.lineas ?? []) {
      const la = locales.porHip.get(a), lb = locales.porHip.get(b);
      if (!la || !lb) continue;
      const pa = P(la), pb = P(lb);
      if (pa && pb) { ctx.moveTo(pa[0], pa[1]); ctx.lineTo(pb[0], pb[1]); }
    }
    ctx.stroke();
    // Estrellas (más grandes las más brillantes; color según su temperatura)
    const limiteMag = vista.campo > 120 ? 4.5 : vista.campo > 60 ? 5 : 5.5;
    for (const { e, l } of locales.estrellas) {
      if (e.magnitud > limiteMag) continue;
      const p = P(l, 0);
      if (!p || p[0] < -10 || p[0] > W + 10 || p[1] < -10 || p[1] > H + 10) continue;
      ctx.fillStyle = colorBV(e.color_bv);
      ctx.globalAlpha = fase === "dia" ? 0.25 : Math.min(1, 0.45 + (5 - e.magnitud) * 0.18);
      ctx.beginPath(); ctx.arc(p[0], p[1], Math.max(0.7, (5.6 - e.magnitud) * 0.62) * zoom, 0, 7); ctx.fill();
    }
    ctx.globalAlpha = 1;
    if (nombres) {
      ctx.font = "600 12px Inter, sans-serif"; ctx.textAlign = "center"; ctx.fillStyle = "rgba(160, 200, 235, 0.85)";
      for (const { c: k, l } of locales.etiquetas) { const p = P(l, 0.2); if (p && k.rango <= (vista.campo > 100 ? 1 : 3)) ctx.fillText(k.nombre, p[0], p[1]); }
      ctx.font = "12px Inter, sans-serif"; ctx.textAlign = "left"; ctx.fillStyle = "rgba(237, 241, 245, 0.85)";
      for (const { e, l } of locales.estrellas) {
        if (!e.nombre || e.magnitud > (vista.campo > 90 ? 1.5 : 2.5)) continue;
        const p = P(l, 0.2); if (p) ctx.fillText(e.nombre, p[0] + 6, p[1] - 5);
      }
    }
    // Planetas, Luna y Sol (su altura y azimut ya vienen calculados por el servidor)
    ctx.textAlign = "left"; ctx.font = "600 13px Inter, sans-serif";
    for (const pl of cielo.planetas) {
      const p = P(deAltAz(pl.alt, pl.az), 0); if (!p) continue;
      ctx.fillStyle = COLOR_PLANETA[pl.nombre] ?? "#fff"; ctx.beginPath(); ctx.arc(p[0], p[1], 4 * zoom, 0, 7); ctx.fill();
      ctx.fillText(pl.nombre, p[0] + 8, p[1] + 4);
    }
    const pl = P(deAltAz(cielo.luna.alt, cielo.luna.az), 0);
    if (pl) { ctx.fillStyle = "#e8e6df"; ctx.beginPath(); ctx.arc(pl[0], pl[1], 9 * zoom, 0, 7); ctx.fill(); ctx.fillText(`Luna (${Math.round((cielo.luna.iluminacion ?? 0) * 100)} %)`, pl[0] + 14, pl[1] + 4); }
    const ps = P(deAltAz(cielo.sol.alt, cielo.sol.az), 0);
    if (ps) { ctx.fillStyle = "#ffd75e"; ctx.beginPath(); ctx.arc(ps[0], ps[1], 12 * zoom, 0, 7); ctx.fill(); ctx.fillText("Sol", ps[0] + 16, ps[1] + 4); }
    // El suelo: todo lo que queda debajo del horizonte se tapa
    const horizonte = new Path2D();
    for (let az = 0; az <= 360; az += 2) {
      const p = P(deAltAz(0, az), -2) as [number, number];
      if (az === 0) horizonte.moveTo(p[0], p[1]); else horizonte.lineTo(p[0], p[1]);
    }
    horizonte.closePath();
    const nadir = P([0, 0, -1], -2);
    const suelo = new Path2D();
    if (nadir && ctx.isPointInPath(horizonte, nadir[0] * dpr, nadir[1] * dpr)) suelo.addPath(horizonte);
    else { suelo.rect(-10, -10, W + 20, H + 20); suelo.addPath(horizonte); }
    ctx.fillStyle = fase === "dia" ? "rgba(40, 52, 40, 0.95)" : "rgba(14, 18, 16, 0.94)";
    ctx.fill(suelo, "evenodd");
    ctx.strokeStyle = "rgba(233, 196, 106, 0.9)"; ctx.lineWidth = 1.5; ctx.stroke(horizonte);
    ctx.fillStyle = "#e9c46a"; ctx.font = "600 14px Inter, sans-serif"; ctx.textAlign = "center";
    for (const [az, t] of CARDINALES) { const p = P(deAltAz(0, az), 0); if (p) ctx.fillText(t, p[0], p[1] + 18); }
  }, [cielo, locales, vista, nombres, catalogo.datos]);

  useEffect(() => { dibujar(); }, [dibujar]);
  useEffect(() => { const f = () => dibujar(); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, [dibujar]);
  useEffect(() => {
    const c = lienzo.current; if (!c) return;
    const f = (e: WheelEvent) => { e.preventDefault(); setVista((v) => ({ ...v, campo: Math.max(15, Math.min(160, v.campo * (e.deltaY > 0 ? 1.12 : 1 / 1.12))) })); };
    c.addEventListener("wheel", f, { passive: false });
    return () => c.removeEventListener("wheel", f);
  }, []);

  const mover = (dx: number, dy: number) => {
    const c = lienzo.current; if (!c) return;
    const grados = vista.campo / c.clientWidth;
    setConSensores(false);
    setVista((v) => ({ ...v, az: ((v.az - dx * grados) % 360 + 360) % 360, alt: Math.max(-30, Math.min(89, v.alt + dy * grados)) }));
  };
  const acercar = (f: number) => setVista((v) => ({ ...v, campo: Math.max(15, Math.min(160, v.campo * f)) }));
  const miUbicacion = () => {
    navigator.geolocation?.getCurrentPosition((p) => { setGps({ lat: p.coords.latitude, lon: p.coords.longitude }); setLugar("gps"); },
      () => setError("No hay permiso para la ubicación: elige una ciudad."), { timeout: 15000 });
  };
  const apuntar = async () => { await sens.activar(); setConSensores(true); };
  const momento = cielo?.momento.slice(0, 16) ?? "";
  const arriba = cielo ? [...cielo.planetas.filter((p) => p.alt > 0), ...(cielo.luna.alt > 0 ? [cielo.luna] : [])].sort((a, b) => b.alt - a.alt) : [];

  return (
    <>
      <Titulo titulo="Planetario">El cielo de un lugar y un momento, con las constelaciones, los planetas y la Luna. Arrastra para mirar alrededor.</Titulo>
      <div className="planetario glass">
        <canvas ref={lienzo} className="esfera" tabIndex={0}
          aria-label={`Cielo visto desde ${sitio?.nombre ?? "el lugar"} mirando al ${direccion(vista.az)} a ${Math.round(vista.alt)}° de altura. Flechas para mirar alrededor, + y − para acercar.`}
          onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); toques.current.set(e.pointerId, { x: e.clientX, y: e.clientY }); }}
          onPointerMove={(e) => {
            const prev = toques.current.get(e.pointerId); if (!prev) return;
            toques.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
            if (toques.current.size === 2) { const [a, b] = [...toques.current.values()]; const dist = Math.hypot(a.x - b.x, a.y - b.y); if (pellizco.current) acercar(pellizco.current / dist); pellizco.current = dist; return; }
            mover(e.clientX - prev.x, e.clientY - prev.y);
          }}
          onPointerUp={(e) => { toques.current.delete(e.pointerId); pellizco.current = null; }}
          onPointerCancel={(e) => { toques.current.delete(e.pointerId); pellizco.current = null; }}
          onKeyDown={(e) => {
            const k: Record<string, () => void> = { ArrowLeft: () => mover(60, 0), ArrowRight: () => mover(-60, 0), ArrowUp: () => mover(0, 60), ArrowDown: () => mover(0, -60), "+": () => acercar(1 / 1.25), "=": () => acercar(1 / 1.25), "-": () => acercar(1.25) };
            if (k[e.key]) { e.preventDefault(); k[e.key](); }
          }} />
        <div className="planetario-barra">
          <select aria-label="Lugar" value={lugar} onChange={(e) => (e.target.value === "gps" ? miUbicacion() : setLugar(e.target.value))}>
            {lugares.datos?.map((l) => <option key={l.id} value={l.id}>{l.nombre}</option>)}
            <option value="gps">Mi ubicación</option>
          </select>
          <input type="datetime-local" aria-label="Fecha y hora del lugar" value={momento} onChange={(e) => e.target.value && setFecha(e.target.value)} />
          <button className="btn chico" onClick={() => setFecha(sumarHoras(momento, -1))}>−1 h</button>
          <button className="btn chico" onClick={() => setFecha(sumarHoras(momento, 1))}>+1 h</button>
          <button className="btn chico" onClick={() => setFecha(null)}>Ahora</button>
          <button className="btn chico" onClick={() => acercar(1 / 1.3)} aria-label="Acercar">+</button>
          <button className="btn chico" onClick={() => acercar(1.3)} aria-label="Alejar">−</button>
          <button className="btn chico" aria-pressed={nombres} onClick={() => setNombres(!nombres)}>Nombres</button>
          <button className="btn chico camara-linea" aria-pressed={conSensores} onClick={() => void apuntar()}>Apuntar con el celular</button>
        </div>
      </div>
      {error && <p className="mal" role="alert">{error}</p>}
      {sens.error && conSensores && <p className="pista">{sens.error}</p>}
      {cielo && (
        <section className="glass card">
          <p>
            <strong>{sitio?.nombre}</strong>, {momento.replace("T", " a las ")} h · {cielo.fase ?? ""} · mirando al {direccion(vista.az)} ({Math.round(vista.az)}°) a {Math.round(vista.alt)}° de altura, campo de {Math.round(vista.campo)}°.
          </p>
          {arriba.length ? (
            <ul className="lista-simple">
              {arriba.map((p) => (
                <li key={p.nombre}>
                  <button className="fila-boton" onClick={() => { setConSensores(false); setVista((v) => ({ ...v, az: p.az, alt: Math.max(10, p.alt) })); }}>{p.nombre}</button>
                  <span className="pista">{Math.round(p.alt)}° de altura, al {direccion(p.az)}</span>
                </li>
              ))}
            </ul>
          ) : <p className="pista">En este momento no hay planetas ni Luna sobre el horizonte.</p>}
          <p className="pista">Estrellas y figuras de las constelaciones: d3-celestial (BSD-3), guardadas en la base de datos. Posiciones del Sol, la Luna y los planetas: astropy, calculadas en el servidor.</p>
        </section>
      )}
    </>
  );
}
