import { useCallback, useEffect, useRef, useState, type PointerEvent as EventoPuntero } from "react";
import { ESCENAS, ErrorApi, enviar, obtener, type FichaFoto } from "../api";

type Rejilla = number[][];
const copiar = (g: Rejilla) => g.map((f) => [...f]);

/** Marcar a mano qué cuadritos de 32 px son cielo (1) y cuáles no (0). Se pinta arrastrando el dedo o el ratón:
 *  si se empieza sobre cielo se pinta «no es cielo», y al revés. Esas marcas son las respuestas correctas con las
 *  que se entrena y se mide el modelo del paso 2. */
export function Etiquetador({ id, siguiente, borrada }: { id: number; siguiente: () => void; borrada: () => void }) {
  const [f, setF] = useState<FichaFoto | null>(null);
  const [cielo, setCielo] = useState<Rejilla>([]);
  const [escena, setEscena] = useState("otra");
  const [pincel, setPincel] = useState(1);              // 1 = un cuadrito, 3 = 3 × 3
  const [historia, setHistoria] = useState<Rejilla[]>([]);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [cambios, setCambios] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const lienzo = useRef<SVGSVGElement>(null);
  const trazo = useRef<{ valor: number } | null>(null);

  const cargar = useCallback(async () => {
    setMensaje(null);
    try {
      const d = await obtener<FichaFoto>(`/entrenamiento/fotos/${id}`);
      setF(d); setCielo(d.cielo); setEscena(d.escena); setHistoria([]); setCambios(false);
    } catch (e) { setMensaje((e as Error).message); }
  }, [id]);
  useEffect(() => { void cargar(); }, [cargar]);

  const celda = (e: EventoPuntero<SVGSVGElement>) => {
    if (!f || !lienzo.current) return null;
    const r = lienzo.current.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * f.ancho, y = ((e.clientY - r.top) / r.height) * f.alto;
    const i = Math.floor(y / f.bloque), j = Math.floor(x / f.bloque);
    return i >= 0 && i < f.filas && j >= 0 && j < f.columnas ? [i, j] as const : null;
  };
  const pintar = (i: number, j: number, valor: number) => {
    setCielo((g) => {
      const r = Math.floor(pincel / 2);
      let cambia = false;
      const n = g.map((fila, a) => fila.map((v, b) => {
        if (Math.abs(a - i) <= r && Math.abs(b - j) <= r && v !== valor) { cambia = true; return valor; }
        return v;
      }));
      return cambia ? n : g;
    });
    setCambios(true);
  };
  const empezar = (e: EventoPuntero<SVGSVGElement>) => {
    const c = celda(e);
    if (!c) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    setHistoria((h) => [...h.slice(-19), copiar(cielo)]);
    trazo.current = { valor: cielo[c[0]][c[1]] ? 0 : 1 };
    pintar(c[0], c[1], trazo.current.valor);
  };
  const mover = (e: EventoPuntero<SVGSVGElement>) => {
    if (!trazo.current) return;
    const c = celda(e);
    if (c) pintar(c[0], c[1], trazo.current.valor);
  };
  const todo = (valor: number) => { setHistoria((h) => [...h.slice(-19), copiar(cielo)]); setCielo(cielo.map((fila) => fila.map(() => valor))); setCambios(true); };
  const deshacer = () => { const h = historia[historia.length - 1]; if (h) { setCielo(h); setHistoria(historia.slice(0, -1)); } };

  const guardar = async (yMas: boolean) => {
    setOcupado(true); setMensaje(null);
    try {
      const r = await enviar<{ cielo: number; total: number }>(`/entrenamiento/fotos/${id}/bloques`, { cielo, escena }, "PUT");
      setCambios(false);
      setMensaje(`Guardado: ${r.cielo} de ${r.total} cuadritos son cielo.`);
      if (yMas) siguiente(); else void cargar();
    } catch (e) { setMensaje(e instanceof ErrorApi ? e.message : "No se pudo guardar."); }
    setOcupado(false);
  };
  const proponer = async () => {
    setOcupado(true);
    try { const d = await enviar<FichaFoto>(`/entrenamiento/fotos/${id}/proponer`); setF(d); setCielo(d.cielo); setHistoria([]); setCambios(false); setMensaje("El modelo activo volvió a proponer las marcas."); }
    catch (e) { setMensaje((e as Error).message); }
    setOcupado(false);
  };
  const quitar = async () => {
    if (!window.confirm("¿Quitar esta foto del conjunto de datos? Se borran también sus marcas.")) return;
    try { await enviar(`/entrenamiento/fotos/${id}`, undefined, "DELETE"); borrada(); }
    catch (e) { setMensaje((e as Error).message); }
  };

  if (!f) return <p className="pista">{mensaje ?? "Cargando la foto…"}</p>;
  const nCielo = cielo.reduce((s, fila) => s + fila.reduce((a, v) => a + v, 0), 0);
  return (
    <section className="glass card etiquetador" aria-label="Marcar cielo y no cielo">
      <div className="cabecera">
        <h2>Foto {f.id}{f.revisada_por ? <span className="chip ok">revisada por {f.revisada_por}</span> : <span className="chip">por revisar</span>}</h2>
        <span className="pista">{f.conjunto === "prueba" ? "Conjunto de prueba (no se usa para aprender)" : "Conjunto de entrenamiento"} · grupo: {f.grupo}</span>
      </div>
      <p className="pista">Arrastra sobre la foto para cambiar los cuadritos: los oscurecidos <strong>no son cielo</strong> (techo, árbol, edificio, suelo). Si empiezas sobre cielo, pintas «no es cielo», y al revés.</p>
      <div className="lienzo-etiquetas" style={{ aspectRatio: `${f.ancho} / ${f.alto}` }}>
        <img src={f.imagen} alt={`Foto de entrenamiento ${f.id}`} draggable={false} />
        <svg ref={lienzo} viewBox={`0 0 ${f.ancho} ${f.alto}`} preserveAspectRatio="none" role="presentation"
          onPointerDown={empezar} onPointerMove={mover} onPointerUp={() => { trazo.current = null; }} onPointerCancel={() => { trazo.current = null; }}>
          {cielo.flatMap((fila, i) => fila.map((v, j) => (
            <rect key={`${i}-${j}`} x={j * f.bloque} y={i * f.bloque} width={f.bloque} height={f.bloque} className={v ? "c" : "nc"} />
          )))}
        </svg>
      </div>
      <p className="pista" aria-live="polite">{nCielo} de {f.filas * f.columnas} cuadritos son cielo ({Math.round((100 * nCielo) / Math.max(1, f.filas * f.columnas))} %).{cambios && " Hay cambios sin guardar."}</p>
      <div className="fila-botones">
        <label className="campo en-linea">Pincel
          <select value={pincel} onChange={(e) => setPincel(Number(e.target.value))}>
            <option value={1}>1 cuadrito</option><option value={3}>3 × 3</option><option value={5}>5 × 5</option>
          </select>
        </label>
        <button className="btn chico" onClick={deshacer} disabled={!historia.length}>Deshacer</button>
        <button className="btn chico" onClick={() => todo(1)}>Todo es cielo</button>
        <button className="btn chico" onClick={() => todo(0)}>Nada es cielo</button>
        <button className="btn chico" onClick={() => void proponer()} disabled={ocupado}>Que lo proponga el modelo</button>
      </div>
      <div className="fila-botones">
        <label className="campo en-linea">Tipo de foto
          <select value={escena} onChange={(e) => { setEscena(e.target.value); setCambios(true); }}>
            {Object.entries(ESCENAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <button className="btn primary" onClick={() => void guardar(true)} disabled={ocupado}>Guardar y seguir</button>
        <button className="btn" onClick={() => void guardar(false)} disabled={ocupado}>Guardar</button>
        <button className="btn chico" onClick={() => void quitar()}>Quitar del conjunto</button>
      </div>
      {mensaje && <p className="pista" role="status">{mensaje}</p>}
      <p className="pista">
        Fuente: {f.fuente === "propia" ? "foto propia del equipo" : <>Wikimedia Commons, {f.autor} ({f.licencia}){f.url_origen && <> · <a href={f.url_origen} target="_blank" rel="noreferrer">ver original</a></>}</>}.
      </p>
    </section>
  );
}
