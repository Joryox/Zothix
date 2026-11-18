import { useEffect, useRef } from "react";

/** Campo de estrellas sutil; se detiene con «reducir movimiento» y cuando la pestaña no se ve. */
export function Cielo() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    const reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let w = 0, h = 0, raf = 0;
    const est = Array.from({ length: 90 }, () => ({ x: Math.random(), y: Math.random(), r: Math.random() * 1.2 + 0.2, v: Math.random() * 0.00004 + 0.00001, f: Math.random() * 6 }));
    const medir = () => { w = c.width = c.clientWidth * devicePixelRatio; h = c.height = c.clientHeight * devicePixelRatio; };
    const color = () => getComputedStyle(document.documentElement).getPropertyValue("--text").trim() || "#fff";
    const pintar = (t: number) => {
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = color();
      for (const e of est) {
        if (!reducir) e.x = (e.x + e.v) % 1;
        ctx.globalAlpha = 0.25 + 0.35 * Math.abs(Math.sin(e.f + t / 2200));
        ctx.beginPath(); ctx.arc(e.x * w, e.y * h, e.r * devicePixelRatio, 0, 7); ctx.fill();
      }
      if (!reducir && !document.hidden) raf = requestAnimationFrame(pintar);
    };
    medir(); pintar(0);
    window.addEventListener("resize", medir);
    return () => { cancelAnimationFrame(raf); window.removeEventListener("resize", medir); };
  }, []);
  return <canvas ref={ref} aria-hidden="true" />;
}
