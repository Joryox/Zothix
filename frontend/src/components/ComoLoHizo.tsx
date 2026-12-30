import type { Calidad, MateriaClave, Metadatos, Recomendada, Resultado } from "../api";
import { Materia, Medidor } from "./ui";
import { NOMBRES_CAPAS, Visor, type Capa } from "./Visor";

/** Qué materia y qué técnica usa cada uno de los 6 pasos (lo mismo que dicen «Cómo funciona» y el documento). */
export const PASOS: { n: number; titulo: string; tecnica: string; materias: MateriaClave[] }[] = [
  { n: 1, titulo: "Leer la foto", tecnica: "Metadatos de la foto (EXIF) o los sensores del celular", materias: [] },
  { n: 2, titulo: "Separar el cielo", tecnica: "Modelo entrenado que clasifica cuadritos de 32 px", materias: ["VCML"] },
  { n: 3, titulo: "Encontrar las estrellas", tecnica: "Diferencia de gaussianas, umbral y centro de cada mancha de luz. El Sol, con tres redes neuronales pequeñas", materias: ["VCML"] },
  { n: 4, titulo: "Reconocer las estrellas", tecnica: "Triángulos de estrellas, búsqueda en un árbol KD y probabilidad (Bayes). La Luna, el Sol y los planetas, con reglas", materias: ["IA"] },
  { n: 5, titulo: "Dibujar y evaluar", tecnica: "Proyección de la cámara (visión) y lógica difusa (inteligencia artificial)", materias: ["VCML", "IA"] },
  { n: 6, titulo: "Explicar y recomendar", tecnica: "Sistema experto: hechos, reglas y lógica difusa para decidir cuál pesa más", materias: ["IA"] },
];

const TODAS = Object.keys(NOMBRES_CAPAS) as Capa[];
/** Para los dibujos de cada paso: solo las capas dadas, sin botones. */
const solo = (...capas: Capa[]) => Object.fromEntries(TODAS.map((c) => [c, capas.includes(c)])) as Record<Capa, boolean>;
const fmt = (n: number, d = 1) => n.toLocaleString("es-MX", { maximumFractionDigits: d, minimumFractionDigits: d });
const pct = (n: number) => `${Math.round(n * 100)} %`;

function fechaLocal(iso: string) {
  const m = iso.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/);
  if (!m) return iso;
  const meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  return `${Number(m[3])} de ${meses[Number(m[2]) - 1]} de ${m[1]}, ${m[4]}:${m[5]} h`;
}
const ORIGEN: Record<string, string> = {
  exif: "de la propia foto (EXIF)", formulario: "escritos en el formulario", mixto: "de la foto y del formulario",
  sensores: "de los sensores del celular", ninguno: "ninguno (la foto no trae datos)",
};

function Datos({ md }: { md: Metadatos }) {
  return (
    <dl className="datos">
      <dt>Fecha y hora</dt><dd>{md.fecha ? fechaLocal(md.fecha) : "no se sabe"}</dd>
      <dt>Lugar</dt><dd>{md.lat != null && md.lon != null ? `${fmt(md.lat, 2)}°, ${fmt(md.lon, 2)}°` : "no se sabe"}</dd>
      <dt>Cámara</dt><dd>{md.camara ?? "no se sabe"}</dd>
      <dt>Dirección</dt><dd>{md.rumbo != null && md.altura != null ? `rumbo ${fmt(md.rumbo, 0)}°, altura ${fmt(md.altura, 0)}°${md.giro != null ? `, giro ${fmt(md.giro, 0)}°` : ""}` : "sin sensores"}</dd>
      <dt>Campo de visión</dt><dd>{md.campo_deg != null ? `${fmt(md.campo_deg, 0)}° (de la distancia focal)` : "se busca solo"}</dd>
      <dt>Datos</dt><dd>{ORIGEN[md.origen] ?? md.origen}</dd>
    </dl>
  );
}

function Difusa({ q }: { q: Calidad }) {
  return (
    <div className="difusa">
      <p>
        Entradas: la estrella más débil que se ve es de <strong>magnitud {fmt(q.entrada.magnitud_limite)}</strong> y el fondo del cielo tiene brillo <strong>{fmt(q.entrada.brillo_fondo, 2)}</strong> (0 negro, 1 blanco).
      </p>
      <div className="grid dos">
        {(["alcance", "fondo"] as const).map((k) => (
          <div key={k}>
            <h3>{k === "alcance" ? "Alcance (estrella más débil)" : "Fondo del cielo"}</h3>
            <ul className="pertenencias">
              {Object.entries(q.pertenencias[k]).map(([nombre, v]) => (
                <li key={nombre}><span>{nombre}</span><Medidor valor={v} etiqueta={`Pertenencia a «${nombre}»`} /><span className="mono">{fmt(v, 2)}</span></li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <h3>Reglas que se activaron</h3>
      <ul className="reglas">
        {q.reglas.map((r) => <li key={r.regla}><span>{r.regla}</span><span className="mono">fuerza {fmt(r.fuerza, 2)}</span></li>)}
      </ul>
      {q.aplica && q.indice != null && <p>Promedio de las conclusiones pesado por su fuerza: <strong>índice {fmt(q.indice, 2)}</strong> → cielo <strong>{q.categoria}</strong>.</p>}
      {q.notas.map((n) => <p key={n} className="pista">{n}</p>)}
    </div>
  );
}

/** Las reglas del sistema experto que eligieron la primera recomendación, de la que más pesó a la que menos. */
function Experto({ x }: { x: Recomendada }) {
  return (
    <div className="difusa">
      <h3>Reglas que se cumplieron con {x.nombre}</h3>
      <ul className="reglas">
        {[...x.reglas].sort((a, b) => b.fuerza * b.valor - a.fuerza * a.valor).map((q) => (
          <li key={q.regla}><span>Si {q.si} → conviene {fmt(q.valor, 2)}</span><span className="mono">fuerza {fmt(q.fuerza, 2)}</span></li>
        ))}
      </ul>
      <p>Promedio de las conclusiones pesado por su fuerza: <strong>{fmt(x.puntaje, 2)}</strong> de 1.</p>
    </div>
  );
}

/** «¿Cómo lo hizo?»: los 6 pasos con lo que el servidor hizo con ESTA foto. */
export function ComoLoHizo({ r }: { r: Resultado }) {
  const p = Object.fromEntries(r.pasos.map((x) => [x.n, x]));
  const d2 = p[2]?.datos as { modelo_nombre?: string; fraccion?: number } | undefined;
  const d3 = p[3]?.datos as { total: number; ruido: number; umbral: number; brillo_fondo: number; rechazadas: Record<string, number> } | undefined;
  const d4 = p[4]?.datos as { hipotesis: number; confianza_log10: number | null; error_px: number | null; campo: number[] | null; k1: number | null } | undefined;
  const d5 = p[5]?.datos as { calidad: Calidad | null } | undefined;
  return (
    <section className="glass card como-lo-hizo" aria-labelledby="como-lo-hizo">
      <h2 id="como-lo-hizo">¿Cómo lo hizo?</h2>
      <p className="muted">Los 6 pasos que hizo el servidor con esta foto. El navegador solo recibe el resultado y lo dibuja.</p>
      <ol className="pasos">
        {PASOS.map((paso) => {
          const hecho = p[paso.n];
          return (
            <li key={paso.n} className={hecho ? "" : "no-hecho"}>
              <div className="cabecera">
                <h3><span className="num">{paso.n}</span>{paso.titulo}</h3>
                {paso.materias.map((m) => <Materia key={m} m={m} />)}
              </div>
              <p className="pista">{paso.tecnica}</p>
              {!hecho && <p className="pista">No se hizo: el análisis se detuvo antes.</p>}
              {hecho && <p>{hecho.resumen}</p>}
              {hecho && paso.n === 1 && <Datos md={r.metadatos} />}
              {hecho && paso.n === 2 && (
                <>
                  <Visor r={r} fijas={solo("noCielo")} controles={false} altoMax="420px" titulo="La foto con lo que no es cielo oscurecido" />
                  <p className="pista">Oscurecido: lo que el modelo «{d2?.modelo_nombre}» decidió que no es cielo ({pct(1 - (d2?.fraccion ?? 0))} de la foto).</p>
                </>
              )}
              {hecho && paso.n === 3 && d3?.umbral != null && (
                <>
                  <Visor r={r} fijas={solo("detectadas", "noCielo")} controles={false} altoMax="420px" titulo="La foto con los puntos de luz encontrados" />
                  <p className="pista">Brillo del fondo {fmt(d3.brillo_fondo, 3)} (0 negro, 1 blanco) · ruido {fmt(d3.ruido, 4)} · se acepta lo que sobresale {fmt(d3.umbral, 4)} o más, 5 veces el ruido.</p>
                </>
              )}
              {hecho && paso.n === 4 && d4 && (
                <>
                  {r.reconocida ? <Visor r={r} fijas={solo("reconocidas", "lineas", "nombres", "soloCielo")} controles={false} altoMax="420px" titulo="Las estrellas reconocidas con las figuras de sus constelaciones" />
                    : r.astros.some((a) => a.visto) && <Visor r={r} fijas={solo("planetas")} controles={false} altoMax="420px" titulo={r.sol ? "El Sol reconocido" : "La Luna reconocida"} />}
                  {d4.hipotesis != null && <p className="pista">
                    Se probaron {d4.hipotesis.toLocaleString("es-MX")} orientaciones en {fmt(hecho.segundos, 2)} s.
                    {d4.confianza_log10 != null && ` La mejor es 10^${fmt(d4.confianza_log10, 0)} veces más probable que una coincidencia por casualidad (se exige 10^9 a ciegas y 10^6 con la brújula).`}
                    {d4.campo && ` Campo de visión: ${fmt(d4.campo[0], 0)}° × ${fmt(d4.campo[1], 0)}°.`}
                  </p>}
                </>
              )}
              {hecho && paso.n === 5 && d5?.calidad && <Difusa q={d5.calidad} />}
              {hecho && paso.n === 6 && r.recomendacion.lista[0] && <Experto x={r.recomendacion.lista[0]} />}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
