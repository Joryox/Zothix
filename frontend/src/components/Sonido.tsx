import { useEffect, useRef, useState } from "react";

interface P { mjd: number; mag: number | null }

/** Sonificación: cada medición es una nota; más brillante (menor magnitud) suena más agudo. Apagado por defecto. */
export function SonidoCurva({ datos, segundos = 8 }: { datos: P[]; segundos?: number }) {
  const [sonando, setSonando] = useState(false);
  const ctx = useRef<AudioContext | null>(null);
  const parar = () => { ctx.current?.close().catch(() => null); ctx.current = null; setSonando(false); };
  useEffect(() => () => parar(), []);
  const d = datos.filter((p) => p.mag !== null) as { mjd: number; mag: number }[];
  if (d.length < 3 || typeof window === "undefined" || !("AudioContext" in window)) return null;
  const tocar = () => {
    const ac = new AudioContext(); ctx.current = ac; setSonando(true);
    const t0 = d[0].mjd, t1 = d[d.length - 1].mjd || t0 + 1;
    const lo = Math.min(...d.map((p) => p.mag)), hi = Math.max(...d.map((p) => p.mag));
    const ganancia = ac.createGain(); ganancia.gain.value = 0.08; ganancia.connect(ac.destination);
    for (const p of d) {
      const t = ac.currentTime + 0.1 + ((p.mjd - t0) / (t1 - t0 || 1)) * segundos;
      const o = ac.createOscillator(); const g = ac.createGain();
      o.frequency.value = 220 + (1 - (p.mag - lo) / (hi - lo || 1)) * 660; // 220 Hz (débil) a 880 Hz (brillante)
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(1, t + 0.01); g.gain.exponentialRampToValueAtTime(0.001, t + 0.18);
      o.connect(g); g.connect(ganancia); o.start(t); o.stop(t + 0.2);
    }
    setTimeout(parar, (segundos + 0.6) * 1000);
  };
  return (
    <div className="pista" style={{ marginTop: 8 }}>
      <button className="btn" onClick={sonando ? parar : tocar} aria-pressed={sonando}>{sonando ? "■ Detener sonido" : "♪ Escuchar la curva"}</button>{" "}
      Cada medición es una nota: más aguda = más brillante; el tiempo se comprime a {segundos} segundos.
    </div>
  );
}
