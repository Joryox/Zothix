import { useEffect, useId, useMemo, useRef, useState } from "react";
import type { Astro, Resultado } from "../api";

/** Las capas que se dibujan sobre la foto. El servidor ya calculó en qué píxel va cada cosa; aquí solo se dibuja. */
export type Capa = "lineas" | "nombres" | "reconocidas" | "estrellas" | "planetas" | "horizonte" | "soloCielo" | "noCielo" | "detectadas";
export const NOMBRES_CAPAS: Record<Capa, string> = {
  lineas: "Constelaciones", nombres: "Nombres", reconocidas: "Estrellas reconocidas", estrellas: "Estrellas del catálogo",
  planetas: "Planetas y Luna", horizonte: "Horizonte y puntos cardinales", soloCielo: "Ocultar detrás de techos y árboles",
  noCielo: "Lo que no es cielo", detectadas: "Puntos de luz detectados",
};
const INICIALES: Record<Capa, boolean> = {
  lineas: true, nombres: true, reconocidas: true, estrellas: false, planetas: true, horizonte: true, soloCielo: true,
  noCielo: false, detectadas: false,
};

/** Color aproximado de una estrella según su índice B−V (negativo azul, positivo rojo). */
function colorEstrella(bv: number): string {
  if (bv < 0) return "#b5d0ff";
  if (bv < 0.4) return "#f4f7ff";
  if (bv < 0.8) return "#fff3d1";
  if (bv < 1.3) return "#ffd9a8";
  return "#ffbb88";
}

const puntos = (t: [number, number][]) => t.map(([x, y]) => `${x},${y}`).join(" ");
interface Etiqueta { x: number; y: number; texto: string; clase: string; tam: number; ancla: "middle" | "start" }

export function Visor({ r, fijas, controles = true, titulo, altoMax = "82vh" }: {
  r: Resultado; fijas?: Partial<Record<Capa, boolean>>; controles?: boolean; titulo?: string; altoMax?: string;
}) {
  const [capas, setCapas] = useState<Record<Capa, boolean>>({ ...INICIALES, ...(fijas ?? {}) });
  const ver = (c: Capa) => (fijas && c in fijas ? !!fijas[c] : capas[c]);
  const id = useId().replace(/:/g, "");
  // Cuántas unidades de la foto mide un píxel de la pantalla: así el texto y los círculos tienen el mismo tamaño
  // en la computadora y en el celular, sin importar el tamaño de la foto.
  const caja = useRef<HTMLDivElement>(null);
  const [u, setU] = useState(r.ancho / 1000);
  useEffect(() => {
    const el = caja.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const o = new ResizeObserver(() => { if (el.clientWidth) setU(r.ancho / el.clientWidth); });
    o.observe(el);
    return () => o.disconnect();
  }, [r.ancho]);
  const paso2 = r.pasos.find((p) => p.n === 2)?.datos as { cielo?: number[][]; bloque?: number } | undefined;
  const paso3 = r.pasos.find((p) => p.n === 3)?.datos as { detectadas?: { x: number; y: number; snr: number }[] } | undefined;
  const bloque = paso2?.bloque ?? 32;
  const estimada = r.modo === "estimada con la brújula";
  const k = r.capas;
  const radio = (a: Astro) => Math.max(1.25 * (a.radio ?? 0), (a.clave === "moon" ? 16 : 10) * u);
  const mascara = ver("soloCielo") && !!paso2?.cielo;

  // Nombres sin encimarse: primero planetas y Luna, luego las constelaciones principales y al final las estrellas,
  // de la más brillante a la más débil. Un nombre que chocaría con otro ya puesto, o que cae fuera del cielo, no se
  // escribe; uno que quedaría cortado por la orilla de la foto se recorre hacia adentro.
  const etiquetas = useMemo(() => {
    const esCielo = (x: number, y: number) => {
      const fila = paso2?.cielo?.[Math.floor(y / bloque)];
      return !fila || fila[Math.floor(x / bloque)] !== 0;
    };
    const letra = 13 * u;
    const lista: Etiqueta[] = [];
    if (ver("planetas")) {
      for (const a of r.astros) {
        const texto = a.certeza === "parece" ? `¿${a.nombre}?` : a.nombre, tam = letra * 1.1;
        const w = 0.6 * tam * texto.length, lejos = radio(a) + 4 * u;
        lista.push({ x: a.x + lejos + w > r.ancho ? a.x - lejos - w : a.x + lejos, y: a.y + 5 * u, texto, clase: "planeta", tam, ancla: "start" });
      }
    }
    if (k && ver("nombres")) {
      for (const c of [...k.constelaciones].sort((a, b) => a.rango - b.rango)) lista.push({ x: c.x, y: c.y, texto: c.nombre, clase: "constelacion", tam: letra * (c.rango === 1 ? 1.3 : 1.15), ancla: "middle" });
      for (const e of k.estrellas.filter((e) => e.nombre).sort((a, b) => a.magnitud - b.magnitud)) lista.push({ x: e.x + 9 * u, y: e.y - 7 * u, texto: e.nombre as string, clase: "estrella", tam: letra, ancla: "start" });
    }
    const puestas: [number, number, number, number][] = [];
    return lista.flatMap((t) => {
      if (mascara && t.clase !== "planeta" && !esCielo(t.x, t.y - t.tam / 2)) return [];
      const w = 0.6 * t.tam * t.texto.length, m = 3 * u;
      const x0 = Math.max(m, Math.min(t.ancla === "middle" ? t.x - w / 2 : t.x, r.ancho - w - m));
      const y = Math.max(t.tam + m, Math.min(t.y, r.alto - 0.25 * t.tam - m));
      const b: [number, number, number, number] = [x0 - m, y - t.tam - m, x0 + w + m, y + 0.25 * t.tam + m];
      if (puestas.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1])) return [];
      puestas.push(b);
      return [{ ...t, x: t.ancla === "middle" ? x0 + w / 2 : x0, y }];
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [k, r.astros, u, capas, fijas, mascara, paso2, bloque, r.ancho, r.alto]);

  const disponibles = (Object.keys(NOMBRES_CAPAS) as Capa[]).filter((c) =>
    c === "noCielo" || c === "soloCielo" ? !!paso2?.cielo && !!k : c === "detectadas" ? !!paso3?.detectadas?.length :
      c === "planetas" ? r.astros.length > 0 : c === "horizonte" ? !!k?.horizonte : !!k);
  const calculados = r.astros.filter((a) => !a.visto);
  return (
    <figure className="visor">
      <div ref={caja} className={`visor-lienzo ${estimada ? "estimada" : ""}`}
        style={{ aspectRatio: `${r.ancho} / ${r.alto}`, maxWidth: `calc(${altoMax} * ${(r.ancho / r.alto).toFixed(4)})` }}>
        <img src={r.imagen} alt={titulo ?? "La fotografía analizada"} />
        <svg viewBox={`0 0 ${r.ancho} ${r.alto}`} preserveAspectRatio="none" aria-hidden="true">
          {mascara && paso2?.cielo && (
            <defs>
              {/* Lo que el paso 2 decidió que es cielo, con la orilla suavizada: lo demás tapa las líneas. */}
              <filter id={`suave-${id}`}><feGaussianBlur stdDeviation={bloque / 3} /></filter>
              <mask id={`cielo-${id}`} maskUnits="userSpaceOnUse" x={0} y={0} width={r.ancho} height={r.alto}>
                <g filter={`url(#suave-${id})`} fill="white">
                  {paso2.cielo.flatMap((fila, i) => fila.map((v, j) => v ? <rect key={`${i}-${j}`} x={j * bloque - 0.5} y={i * bloque - 0.5} width={bloque + 1} height={bloque + 1} /> : null))}
                </g>
              </mask>
            </defs>
          )}
          {ver("noCielo") && paso2?.cielo && (
            <g className="capa-no-cielo">
              {paso2.cielo.flatMap((fila, i) => fila.map((v, j) => v ? null : (
                <rect key={`${i}-${j}`} x={j * bloque} y={i * bloque} width={bloque} height={bloque} />)))}
            </g>
          )}
          {ver("horizonte") && k?.horizonte && (
            <g className="capa-horizonte">
              {k.horizonte.map((t, i) => <polyline key={i} points={puntos(t)} vectorEffect="non-scaling-stroke" />)}
              {k.cardinales.map((c) => <text key={c.texto} x={c.x} y={c.y - 8 * u} fontSize={15 * u} textAnchor="middle">{c.texto}</text>)}
            </g>
          )}
          <g mask={mascara ? `url(#cielo-${id})` : undefined}>
            {ver("lineas") && k && (
              <g className="capa-lineas">
                {k.lineas.flatMap((l, i) => l.tramos.map((t, j) => <polyline key={`${i}-${j}`} points={puntos(t)} vectorEffect="non-scaling-stroke" />))}
              </g>
            )}
            {ver("estrellas") && k && (
              <g className="capa-estrellas">
                {k.estrellas.map((e) => <circle key={e.hip} cx={e.x} cy={e.y} r={Math.max(1.3, 4.6 - 0.75 * e.magnitud) * u} fill={colorEstrella(e.color_bv)} />)}
              </g>
            )}
          </g>
          {ver("detectadas") && paso3?.detectadas && (
            <g className="capa-detectadas">
              {paso3.detectadas.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r={7 * u} vectorEffect="non-scaling-stroke" />)}
            </g>
          )}
          {ver("reconocidas") && (
            <g className="capa-reconocidas">
              {r.estrellas.map((e) => <circle key={e.hip} cx={e.x} cy={e.y} r={9 * u} vectorEffect="non-scaling-stroke" />)}
            </g>
          )}
          {ver("planetas") && (
            <g className="capa-planetas">
              {r.astros.map((a) => <circle key={a.clave} className={`${a.clave} ${a.visto ? "visto" : "calculado"}`} cx={a.x} cy={a.y} r={radio(a)} vectorEffect="non-scaling-stroke" />)}
            </g>
          )}
          <g className="capa-nombres">
            {etiquetas.map((t) => <text key={`${t.clase}-${t.texto}`} className={t.clase} x={t.x} y={t.y} fontSize={t.tam} textAnchor={t.ancla}>{t.texto}</text>)}
          </g>
        </svg>
        {estimada && <span className="sello">Posición estimada con la brújula (puede fallar 10–20°)</span>}
        {r.modo === "corregida con la Luna" && !!k && <span className="sello">Dibujado con la brújula, corregida con la Luna</span>}
      </div>
      {ver("planetas") && r.astros.length > 0 && (
        <figcaption className="leyenda pista">
          {calculados.length < r.astros.length && <span><i className="marca visto" />Lo que vi en la foto</span>}
          {calculados.length > 0 && <span><i className="marca calculado" />{calculados.map((a) => a.nombre).join(", ")}: debería estar aquí, pero no se ve. Solo lo calculé.</span>}
        </figcaption>
      )}
      {controles && (
        <fieldset className="capas">
          <legend className="sr-only">Capas del dibujo</legend>
          {disponibles.map((c) => (
            <label key={c} className={`chip-capa ${capas[c] ? "on" : ""}`}>
              <input type="checkbox" checked={capas[c]} onChange={() => setCapas({ ...capas, [c]: !capas[c] })} />
              {NOMBRES_CAPAS[c]}
            </label>
          ))}
        </fieldset>
      )}
    </figure>
  );
}
