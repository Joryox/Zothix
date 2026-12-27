import { useEffect, useRef, useState, type DragEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { conReintento, enviarArchivos, explicarFalla, type Lugar, type Resultado } from "../api";
import { ComoLoHizo, PASOS } from "../components/ComoLoHizo";
import { Medidor, Titulo } from "../components/ui";
import { Visor } from "../components/Visor";
import { MAX_MB, prepararFoto } from "../foto";
import { useApi } from "../hooks";
import { direccion, useSensores, type Lectura } from "../sensores";

/** Fotos de ejemplo (Wikimedia Commons, licencias libres; créditos en public/ejemplos/CREDITOS.md). */
const EJEMPLOS = [
  { archivo: "via_lactea.jpg", texto: "Orión y la Vía Láctea", credito: "Pulperm Phungprachit, CC BY-SA 4.0" },
  { archivo: "noche_arboles.jpg", texto: "Cielo con árboles", credito: "U.S. Marine Corps, dominio público" },
  { archivo: "luna_arbol.jpg", texto: "Un árbol y la Luna", credito: "Chibi Medako, CC BY 3.0" },
  { archivo: "dia_azul.jpg", texto: "Una foto de día", credito: "Yowan christo, CC BY-SA 4.0" },
];
const ahoraLocal = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };
const fmt = (n: number, d = 1) => n.toLocaleString("es-MX", { maximumFractionDigits: d, minimumFractionDigits: d });

type Fijada = Lectura & { momento: string };

export default function Analizar() {
  const lugares = useApi<Lugar[]>("/lugares");
  const sens = useSensores();
  const [archivo, setArchivo] = useState<File | null>(null);
  const [vista, setVista] = useState<string | null>(null);    // la foto elegida, para verla mientras se analiza
  const [credito, setCredito] = useState<string | null>(null);
  const [lectura, setLectura] = useState<Fijada | null>(null); // hora y lugar al tomar la foto; la dirección, solo si se fija
  const [fecha, setFecha] = useState("");
  const [lugar, setLugar] = useState("");                      // id de /lugares, "gps" o "" (lo de la foto)
  const [compartir, setCompartir] = useState(false);
  const [arrastrando, setArrastrando] = useState(false);
  const [esperando, setEsperando] = useState(false);
  const [reintentando, setReintentando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [r, setR] = useState<Resultado | null>(null);
  const resultado = useRef<HTMLDivElement>(null);
  const campoFecha = useRef<HTMLInputElement>(null);
  const lista = useRef<{ de: File; foto: Promise<File> } | null>(null);   // la foto ya reducida, para no repetirlo

  useEffect(() => () => { if (vista) URL.revokeObjectURL(vista); }, [vista]);
  // /analizar?ejemplo=via_lactea.jpg abre directamente un ejemplo (para la presentación y las capturas).
  const [params] = useSearchParams();
  const pedido = EJEMPLOS.find((x) => x.archivo === params.get("ejemplo"));
  const yaPedido = useRef(false);
  useEffect(() => {
    if (pedido && !yaPedido.current) { yaPedido.current = true; void ejemplo(pedido); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pedido]);

  const analizar = async (f: File | null = archivo, l: Fijada | null = lectura) => {
    if (!f || esperando) return;
    setEsperando(true); setReintentando(false); setError(null); setR(null);
    if (lista.current?.de !== f) lista.current = { de: f, foto: prepararFoto(f) };
    const foto = await lista.current.foto;
    if (foto.size > MAX_MB * 1024 * 1024) {
      setError(`La foto pesa ${fmt(foto.size / 1024 / 1024, 0)} MB y el máximo son ${MAX_MB}. Elige una más ligera.`);
      setEsperando(false);
      return;
    }
    const datos = new FormData();
    datos.append("foto", foto, f.name);
    if (l?.rumbo != null && l.altura != null) {
      datos.append("rumbo", String(l.rumbo)); datos.append("altura", String(l.altura));
      if (l.giro != null) datos.append("giro", String(l.giro));
    }
    const gps = l && l.lat != null && l.lon != null;
    if (lugar && lugar !== "gps") datos.append("lugar", lugar);
    else if ((lugar === "gps" || !lugar) && gps && l) { datos.append("lat", String(l.lat)); datos.append("lon", String(l.lon)); }
    if (fecha) datos.append("fecha", fecha);
    else if (l) datos.append("fecha", l.momento);   // foto recién tomada: la hora es ahora
    datos.append("compartir_lugar", compartir ? "true" : "false");
    try {
      const res = await conReintento((corte) => enviarArchivos<Resultado>("/analisis", datos, corte), () => setReintentando(true));
      setR(res);
      if (!window.location.search.includes("captura")) setTimeout(() => resultado.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    } catch (e) {
      setError(explicarFalla(e));
    }
    setEsperando(false);
  };

  const elegir = (f: File | null, l: Fijada | null = null, c: string | null = null) => {
    setArchivo(f); setR(null); setError(null); setLectura(l); setCredito(c);
    setVista(f ? URL.createObjectURL(f) : null);
    if (f) void analizar(f, l);
  };
  const deCamara = (f: File | null) => {
    // La brújula no se lee aquí: la cámara ya se cerró y el celular va hacia abajo. Vale solo si se toca «Fijar dirección».
    const l = f && sens.activos ? { rumbo: null, altura: null, giro: null, lat: sens.lat, lon: sens.lon, precision: sens.precision, momento: ahoraLocal() } : null;
    elegir(f, l);
  };
  const fijar = () => {
    if (!lectura || sens.rumbo == null) return;
    const l = { ...lectura, rumbo: sens.rumbo, altura: sens.altura, giro: sens.giro };
    setLectura(l); void analizar(archivo, l);
  };
  const soltar = (e: DragEvent) => { e.preventDefault(); setArrastrando(false); elegir(e.dataTransfer.files?.[0] ?? null); };
  const ejemplo = async (x: typeof EJEMPLOS[number]) => {
    try {
      const b = await (await fetch(`/ejemplos/${x.archivo}`)).blob();
      elegir(new File([b], x.archivo, { type: "image/jpeg" }), null, `Foto de ejemplo: ${x.credito} (Wikimedia Commons).`);
    } catch { setError("No pude cargar la foto de ejemplo."); }
  };
  const errorMedio = r?.pasos.find((p) => p.n === 4)?.datos.error_px as number | undefined;   // el mismo del paso 4 y de Oracle
  const sinFecha = r && !r.metadatos.fecha;
  const sinLugar = r && r.metadatos.lat == null;

  return (
    <>
      <Titulo titulo="Analizar una foto del cielo">
        Sube o toma una foto del cielo de noche. El servidor reconoce las estrellas y dibuja encima las constelaciones,
        los planetas y la Luna. La foto no se guarda.
      </Titulo>

      <section className="glass card">
        <label className={`zona-foto ${arrastrando ? "encima" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setArrastrando(true); }} onDragLeave={() => setArrastrando(false)} onDrop={soltar}>
          <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" disabled={esperando}
            onChange={(e) => { elegir(e.target.files?.[0] ?? null); e.target.value = ""; }} />
          <strong>{archivo ? archivo.name : "Elige o arrastra una foto"}</strong>
          <span className="pista">JPEG, PNG o WebP (no HEIC), hasta 15 MB</span>
        </label>
        <label className="btn primary camara" onClick={() => { void sens.activar(); }}>
          Tomar foto con la cámara
          <input type="file" accept="image/*" capture="environment" className="sr-only" disabled={esperando}
            onChange={(e) => { deCamara(e.target.files?.[0] ?? null); e.target.value = ""; }} />
        </label>
        {sens.activos && (
          <p className="pista" aria-live="polite">
            {sens.rumbo != null ? `Brújula: ${sens.rumbo}° (${direccion(sens.rumbo)}), ${sens.altura}° sobre el horizonte` : "Buscando la brújula…"}
            {" · "}{sens.lat != null ? `GPS ±${sens.precision} m` : "buscando el GPS…"}
          </p>
        )}
        {sens.error && <p className="pista">{sens.error}</p>}
        {lectura && (
          <div className="aviso">
            <p>
              {lectura.rumbo != null ? `Dirección fijada: hacia el ${direccion(lectura.rumbo)} (${lectura.rumbo}°), a ${lectura.altura}° sobre el horizonte.` : "La foto se reconoce solo con sus estrellas, sin la brújula."}
            </p>
            {sens.rumbo != null && (
              <p>Para ayudar a la búsqueda, apunta otra vez a donde tomaste la foto y toca{" "}
                <button className="btn chico" onClick={fijar} disabled={esperando}>Fijar dirección</button></p>
            )}
          </div>
        )}
        <div className="ejemplos">
          <span className="pista">Ejemplos:</span>
          {EJEMPLOS.map((x) => <button key={x.archivo} className="btn chico" onClick={() => void ejemplo(x)} disabled={esperando}>{x.texto}</button>)}
        </div>
        <details className="tecnico" open={!!(sinFecha || sinLugar)}>
          <summary>Fecha y lugar (opcional: para reconocer mejor la Luna y dibujar los planetas y el horizonte)</summary>
          <div className="grid dos">
            <label className="campo">Fecha y hora en que se tomó (hora del lugar)
              <input ref={campoFecha} type="datetime-local" value={fecha} onChange={(e) => setFecha(e.target.value)} />
            </label>
            <label className="campo">Lugar
              <select value={lugar} onChange={(e) => setLugar(e.target.value)}>
                <option value="">El de la foto (si lo trae)</option>
                {lectura?.lat != null && <option value="gps">Mi ubicación (GPS)</option>}
                {lugares.datos?.map((l) => <option key={l.id} value={l.id}>{l.nombre}, {l.estado}</option>)}
              </select>
            </label>
          </div>
          <label className="consentimiento">
            <input type="checkbox" checked={compartir} onChange={(e) => setCompartir(e.target.checked)} />
            Guardar el lugar aproximado (redondeado a unos 11 km) junto con el análisis
          </label>
          {archivo && <button className="btn" onClick={() => void analizar()} disabled={esperando}>Volver a analizar con estos datos</button>}
        </details>
      </section>

      {error && (
        <div className="aviso" role="alert">
          <p className="mal">{error}</p>
          {archivo && <button className="btn" onClick={() => void analizar()} disabled={esperando}>Intentar otra vez</button>}
        </div>
      )}

      {esperando && (
        <section className="glass card analizando" aria-live="polite">
          {vista && <img src={vista} alt="La foto que se está analizando" className="previa" />}
          <div>
            <p><strong>{reintentando ? "Se cortó la conexión. Lo intento otra vez…" : "El servidor está analizando la foto…"}</strong> (unos segundos)</p>
            <ol className="lista-pasos-corta">{PASOS.map((p) => <li key={p.n}>{p.titulo}</li>)}</ol>
          </div>
        </section>
      )}

      {r && (
        <div ref={resultado} className="resultado">
          <section className="glass card">
            <p className="grande" role="status">{r.mensaje}</p>
            {r.capas || r.astros.length ? <Visor r={r} /> : <img src={r.imagen} alt="La foto analizada" className="figura" />}
            {credito && <p className="pista">{credito}</p>}
            {r.luna && (   // las reglas 6 y 8 piden la dirección de la cámara; las demás, la fecha y el lugar
              <>
                {r.luna.detalle && <p>{r.luna.detalle}</p>}
                <p><strong>Cómo lo supe:</strong> {r.luna.porque}</p>
                {r.luna.pregunta && (
                  <p className="aviso">
                    {r.luna.pregunta}{" "}
                    {![6, 8].includes(r.luna.regla) && <button className="btn chico" onClick={() => campoFecha.current?.focus()}>Escribir la fecha y el lugar</button>}
                  </p>
                )}
              </>
            )}
            {(sinFecha || sinLugar) && r.reconocida && !r.luna?.pregunta && (
              <p className="aviso">
                {sinFecha ? "La foto no trae la fecha" : "La foto no trae el lugar"}: escríbelo en «Fecha y lugar» y vuelve a
                analizar para dibujar {sinFecha ? "los planetas, la Luna y el horizonte" : "el horizonte y los puntos cardinales"}.
              </p>
            )}
          </section>

          {r.reconocida && (
            <div className="grid tres">
              <section className="glass card">
                <h2>Constelaciones</h2>
                <ul className="lista-simple">
                  {r.constelaciones.map((c) => <li key={c.abreviatura}><span>{c.nombre}</span><span className="pista">{c.estrellas} {c.estrellas === 1 ? "estrella" : "estrellas"}</span></li>)}
                </ul>
                {r.centro && <p className="pista">Centro de la foto: {r.centro.constelacion_nombre}.</p>}
              </section>
              <section className="glass card">
                <h2>Estrellas más brillantes</h2>
                <ul className="lista-simple">
                  {[...r.estrellas].sort((a, b) => a.magnitud - b.magnitud).slice(0, 8).map((e) => (
                    <li key={e.hip}><span>{e.nombre}</span><span className="pista">magnitud {fmt(e.magnitud)}</span></li>
                  ))}
                </ul>
                <p className="pista">{r.estrellas.length} reconocidas; error medio {fmt(errorMedio ?? 0, 2)} px.</p>
              </section>
              <section className="glass card">
                <h2>Planetas, Luna y calidad</h2>
                {r.astros.length ? (
                  <ul className="lista-simple">
                    {r.astros.map((a) => <li key={a.clave}><span>{a.nombre}</span><span className="pista">{a.visto ? "se ve en la foto" : "solo se calculó"}</span></li>)}
                  </ul>
                ) : <p className="pista">{r.luna?.respuesta === "no cuadra" ? "No los dibujo: la fecha o el lugar no cuadran con la foto."
                  : r.cuerpos ? "Ningún planeta ni la Luna caen dentro de la foto." : "Sin fecha no se pueden calcular los planetas ni la Luna."}</p>}
                {r.calidad?.aplica && r.calidad.indice != null && (
                  <>
                    <p>Cielo <strong>{r.calidad.categoria}</strong></p>
                    <Medidor valor={r.calidad.indice} etiqueta="Índice de cielo oscuro" />
                    <p className="pista">Índice {fmt(r.calidad.indice, 2)} de 1, estimado con lógica difusa.</p>
                  </>
                )}
              </section>
            </div>
          )}

          <ComoLoHizo r={r} />
          <p className="pista derecha">El servidor tardó {fmt(r.segundos, 1)} s · análisis n.º {r.id} guardado en la base de datos (sin la foto).</p>
        </div>
      )}
    </>
  );
}
