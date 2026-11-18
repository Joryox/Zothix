/** Gráficas en SVG que respetan el modo claro y oscuro (usan las variables de color del diseño). */
export function Barras({ datos, max = 1, formato = (v: number) => v.toFixed(3), resaltar }: {
  datos: { etiqueta: string; valor: number; error?: number }[]; max?: number; formato?: (v: number) => string; resaltar?: string;
}) {
  const alto = 30, ancho = 820, izq = 360;
  return (
    <svg className="grafica" viewBox={`0 0 ${ancho} ${datos.length * alto + 10}`} role="img" aria-label="Gráfica de barras" style={{ width: "100%", height: "auto" }}>
      {datos.map((d, i) => {
        const w = Math.max(2, ((ancho - izq - 70) * Math.max(0, d.valor)) / max);
        return (
          <g key={d.etiqueta} transform={`translate(0 ${i * alto + 4})`}>
            <text x={izq - 8} y={17} textAnchor="end" fontSize="12">{d.etiqueta}</text>
            <rect x={izq} y={4} width={w} height={18} rx={5} fill={d.etiqueta === resaltar ? "var(--accent)" : "var(--text-muted)"} opacity={d.etiqueta === resaltar ? 1 : 0.55} />
            <text x={izq + w + 6} y={17} fontSize="12">{formato(d.valor)}</text>
          </g>
        );
      })}
    </svg>
  );
}

export function MatrizCalor({ matriz, clases, nombres }: { matriz: number[][]; clases: string[]; nombres?: Record<string, string> }) {
  const max = Math.max(1, ...matriz.flat());
  const n = (c: string) => nombres?.[c] ?? c;
  return (
    <div style={{ overflowX: "auto" }}>
      <table className="tabla-calor">
        <thead><tr><th>Real ↓ · Predicho →</th>{clases.map((c) => <th key={c} title={n(c)}>{c}</th>)}</tr></thead>
        <tbody>{matriz.map((fila, i) => (
          <tr key={clases[i]}><th title={n(clases[i])}>{n(clases[i])}</th>{fila.map((v, j) => (
            <td key={j} style={{ background: v ? `color-mix(in srgb, var(--calor-1) ${Math.round((v / max) * 100)}%, var(--calor-0))` : undefined, fontWeight: i === j ? 700 : 400, color: v / max > 0.55 ? "var(--accent-ink)" : undefined }}>{v}</td>
          ))}</tr>
        ))}</tbody>
      </table>
    </div>
  );
}

export function Linea({ series, etiquetaX }: { series: { nombre: string; valores: number[]; color: string }[]; etiquetaX: string }) {
  const W = 640, H = 220, m = { l: 40, r: 12, t: 12, b: 34 };
  const n = Math.max(...series.map((s) => s.valores.length));
  const max = Math.max(1, ...series.flatMap((s) => s.valores));
  const x = (i: number) => m.l + (i / Math.max(1, n - 1)) * (W - m.l - m.r);
  const y = (v: number) => m.t + (1 - v / max) * (H - m.t - m.b);
  return (
    <figure style={{ margin: 0 }}>
      <svg className="grafica" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Gráfica de líneas" style={{ width: "100%", height: "auto" }}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => <g key={f}><line x1={m.l} x2={W - m.r} y1={y(f * max)} y2={y(f * max)} stroke="var(--border)" /><text x={m.l - 6} y={y(f * max) + 4} textAnchor="end" fontSize="11">{(f * max).toFixed(2)}</text></g>)}
        {series.map((s) => <polyline key={s.nombre} fill="none" stroke={s.color} strokeWidth="2.2" points={s.valores.map((v, i) => `${x(i)},${y(v)}`).join(" ")} />)}
        <text x={W / 2} y={H - 6} textAnchor="middle" fontSize="11">{etiquetaX}</text>
      </svg>
      <figcaption className="pista">{series.map((s) => <span key={s.nombre} style={{ marginRight: 14 }}><span style={{ color: s.color }}>━</span> {s.nombre}</span>)}</figcaption>
    </figure>
  );
}
