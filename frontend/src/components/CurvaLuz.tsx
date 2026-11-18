interface P { mjd: number; mag: number | null; err: number | null; banda: string }
const COLORES: Record<string, string> = { u: "var(--banda-u)", g: "var(--ok)", r: "var(--bad)", i: "var(--warn)", z: "var(--banda-z)", y: "var(--banda-y)" };
const ORDEN = ["u", "g", "r", "i", "z", "y"];

/** Curva de luz en SVG: magnitud (invertida: arriba = más brillante) contra días. */
export function CurvaLuz({ datos }: { datos: P[] }) {
  const d = datos.filter((p) => p.mag !== null);
  if (d.length < 2) return <p className="muted">Pocas detecciones para dibujar la curva.</p>;
  const W = 640, H = 260, m = { l: 46, r: 14, t: 12, b: 34 };
  const t0 = Math.min(...d.map((p) => p.mjd)), t1 = Math.max(...d.map((p) => p.mjd));
  const mags = d.map((p) => p.mag as number);
  const lo = Math.min(...mags) - 0.3, hi = Math.max(...mags) + 0.3;
  const x = (t: number) => m.l + ((t - t0) / (t1 - t0 || 1)) * (W - m.l - m.r);
  const y = (v: number) => m.t + ((v - lo) / (hi - lo || 1)) * (H - m.t - m.b);
  const ticks = Array.from({ length: 5 }, (_, i) => lo + ((hi - lo) * i) / 4);
  return (
    <figure style={{ margin: 0 }}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Curva de luz: magnitud contra tiempo" style={{ width: "100%", height: "auto" }}>
        {ticks.map((v) => (
          <g key={v}>
            <line x1={m.l} x2={W - m.r} y1={y(v)} y2={y(v)} stroke="var(--border)" strokeWidth="1" />
            <text x={m.l - 6} y={y(v) + 4} textAnchor="end" fontSize="11" fill="var(--text-muted)">{v.toFixed(1)}</text>
          </g>
        ))}
        {d.map((p, i) => (
          <g key={i}>
            {p.err ? <line x1={x(p.mjd)} x2={x(p.mjd)} y1={y((p.mag as number) - p.err)} y2={y((p.mag as number) + p.err)} stroke={COLORES[p.banda] ?? "var(--accent)"} opacity=".6" /> : null}
            <circle cx={x(p.mjd)} cy={y(p.mag as number)} r="3.2" fill={COLORES[p.banda] ?? "var(--accent)"} />
          </g>
        ))}
        <text x={W / 2} y={H - 6} textAnchor="middle" fontSize="11" fill="var(--text-muted)">días desde la primera detección (MJD {t0.toFixed(1)})</text>
        <text x="12" y={H / 2} fontSize="11" fill="var(--text-muted)" transform={`rotate(-90 12 ${H / 2})`} textAnchor="middle">magnitud</text>
      </svg>
      <figcaption className="muted" style={{ fontSize: ".8rem" }}>
        {ORDEN.filter((b) => d.some((p) => p.banda === b)).map((b) => (
          <span key={b} style={{ marginRight: 12 }}><span style={{ color: COLORES[b] }}>●</span> banda {b}</span>
        ))}
      </figcaption>
    </figure>
  );
}
