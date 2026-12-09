import { useState, type DragEvent } from "react";
import { Link } from "react-router-dom";
import { ErrorApi, enviarArchivos } from "../api";
import { ComoLeer, Materia, Medidor, Tecnico } from "../components/ui";
import { useApi } from "../hooks";
import { direccion, useSensores, type Lectura } from "../sensores";
import "../styles/tu_cielo.css";

interface Lugar { id: string; nombre: string; estado: string; lat: number; lon: number; elev: number; zona: string }
interface Constelacion { nombre: string; abrev: string; destacada: boolean; alt: number; az: number; direccion: string; en_tu_direccion: boolean | null }
interface ObjetoArriba { id?: number; nombre: string; tipo: string; alt: number; az: number; direccion: string; en_tu_direccion: boolean | null }
interface Regla { regla: string; conclusion: string; fuerza: number }
export interface ResultadoCielo {
  resumen: string; notas: string[]; limites: string[]; aviso_objetos: string | null;
  guardada: { ok: boolean; id?: number; lat?: number; lon?: number; motivo?: string } | null;
  metadatos: { fecha: string; lat: number; lon: number; alt_m: number | null; rumbo: number | null; rumbo_origen: "exif" | "celular" | null; focal_35mm: number | null;
    camara: string | null; origen: string; campo_deg: number };
  cielo: { fase: string; fase_clave: "dia" | "crepusculo" | "noche"; momento_local: string;
    sol: { alt: number; az: number; direccion: string };
    luna: { alt: number; az: number; iluminacion: number; direccion: string; sobre_horizonte: boolean };
    rumbo: number | null; campo_deg: number | null; constelaciones: Constelacion[]; constelaciones_en_tu_direccion: string[];
    objetos: ObjetoArriba[]; objetos_resumen: { sobre_horizonte: number; total: number; por_tipo: Record<string, number> };
    aviso_constelaciones: string | null };
  foto: { n_estrellas: number; brillo_fondo: number; aspecto: string; razones: string[]; imagen_marcada: string;
    ruido_sigma: number; umbral: number; manchas: number; rechazadas: Record<string, number>;
    tamano_original: number[]; tamano_analisis: number[]; color: { azul: number; rojo_entre_azul: number } };
  oscuridad: { aplica: boolean; indice: number | null; categoria: string | null; mensaje: string; coincide: boolean;
    nota: string | null; aspecto: string; reglas: Regla[];
    pertenencias: { estrellas: Record<string, number>; brillo: Record<string, number> } };
}
interface Resumen { total: number; por_categoria: Record<string, number> }

const EJEMPLOS = [
  { archivo: "noche_tesh.jpg", texto: "Noche en Huixquilucan" },
  { archivo: "dia_cdmx.jpg", texto: "De día en la CDMX" },
  { archivo: "sin_datos.jpg", texto: "Sin metadatos (como por WhatsApp)" },
];
const ORIGEN: Record<string, string> = {
  exif: "leídos de la foto (metadatos EXIF)", formulario: "los escribiste tú", mixto: "parte de la foto y parte escritos por ti",
};
// Cuando la fecha y el lugar los midió el celular (GPS y reloj) al tomar la foto, no los «escribió» la persona.
const ORIGEN_CELULAR: Record<string, string> = {
  exif: "leídos de la foto (metadatos EXIF)", formulario: "medidos por tu celular al tomar la foto (GPS y reloj)",
  mixto: "parte de la foto y parte medidos por tu celular",
};
const LIMITE_BRUJULA = "La brújula del celular puede fallar de 10 a 20° cerca de metal o imanes: calíbrala moviendo el celular en forma de 8 y sostenlo vertical al tomar la foto.";
const ahoraLocal = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };
const fmt = (n: number, d = 1) => n.toLocaleString("es-MX", { maximumFractionDigits: d, minimumFractionDigits: d });

function fechaLocal(iso: string) {
  // La hora tal como la vio la persona (la del lugar), sin convertirla a la zona del navegador.
  const m = iso.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/);
  if (!m) return iso;
  const meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  return `${Number(m[3])} de ${meses[Number(m[2]) - 1]} de ${m[1]}, ${m[4]}:${m[5]} h`;
}

export default function TuCielo() {
  const lugares = useApi<Lugar[]>("/tu-cielo/lugares");
  const [archivo, setArchivo] = useState<File | null>(null);
  const [guardar, setGuardar] = useState(false);
  const [arrastrando, setArrastrando] = useState(false);
  const [esperando, setEsperando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [faltan, setFaltan] = useState<string[]>([]);
  const [fecha, setFecha] = useState("");
  const [lugar, setLugar] = useState("");
  const [r, setR] = useState<ResultadoCielo | null>(null);
  const sens = useSensores();
  // Lo que midieron los sensores en el momento de tomar la foto (solo con el botón de cámara).
  const [lectura, setLectura] = useState<(Lectura & { momento: string }) | null>(null);
  const [usoCelular, setUsoCelular] = useState(false);

  const elegir = (f: File | null) => {
    setArchivo(f); setR(null); setError(null); setFaltan([]); setFecha(""); setLugar(""); setLectura(null);
  };
  const deCamara = (f: File | null) => {
    elegir(f);
    if (f && sens.activos) setLectura({ rumbo: sens.rumbo, altura: sens.altura, lat: sens.lat, lon: sens.lon, precision: sens.precision, momento: ahoraLocal() });
  };
  const soltar = (e: DragEvent) => { e.preventDefault(); setArrastrando(false); elegir(e.dataTransfer.files?.[0] ?? null); };
  const ejemplo = async (nombre: string) => {
    try {
      const b = await (await fetch(`/ejemplos/${nombre}`)).blob();
      elegir(new File([b], nombre, { type: "image/jpeg" }));
    } catch { setError("No pude cargar la foto de ejemplo."); }
  };
  const analizar = async () => {
    if (!archivo || esperando) return;
    if (faltan.includes("fecha") && !fecha) { setError("Escribe la fecha y la hora en que tomaste la foto."); return; }
    if (faltan.includes("lugar") && !lugar) { setError("Elige el lugar más cercano a donde tomaste la foto."); return; }
    const datos = new FormData();
    datos.append("foto", archivo);
    // Sensores del celular: el rumbo siempre; el GPS y la hora solo si la persona no eligió otros.
    const gps = lectura && lectura.lat != null && lectura.lon != null && !lugar;
    if (lectura?.rumbo != null) datos.append("rumbo", String(lectura.rumbo));
    if (gps) { datos.append("lat", String(lectura.lat)); datos.append("lon", String(lectura.lon)); }
    if (fecha) datos.append("fecha", fecha);
    else if (gps && lectura) datos.append("fecha", lectura.momento);
    setUsoCelular(Boolean(gps));
    if (lugar) datos.append("lugar", lugar);
    datos.append("guardar", guardar ? "true" : "false");
    setEsperando(true); setError(null); setR(null);
    try {
      setR(await enviarArchivos<ResultadoCielo>("/tu-cielo", datos));
      setFaltan([]);
    } catch (e) {
      const f = e instanceof ErrorApi && e.estado === 422 ? (e.datos as { faltan?: string[] } | null)?.faltan : undefined;
      if (f?.length) setFaltan(f);
      setError((e as Error).message);
    }
    setEsperando(false);
  };

  return (
    <>
      <div className="cabecera">
        <h1 style={{ margin: 0 }}>Mira tu cielo</h1>
        <span style={{ display: "flex", gap: 8 }}><Materia m="VCML" /><Materia m="IA" /></span>
      </div>
      <p className="muted" style={{ maxWidth: 780 }}>
        Sube una foto del cielo tomada con tu celular. SothiX lee cuándo y dónde la tomaste, calcula qué había arriba en ese
        momento, cuenta las estrellas que se ven y estima qué tan oscuro es tu cielo. Funciona sin internet y <strong>la foto
        nunca se guarda</strong>. Si das permiso, solo el resultado (con el lugar redondeado a ~1 km) se suma a un registro
        ciudadano de la calidad del cielo nocturno en México, como el programa Globe at Night.
      </p>

      <section className="glass card">
        <label className={`zona-foto ${arrastrando ? "encima" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setArrastrando(true); }} onDragLeave={() => setArrastrando(false)} onDrop={soltar}>
          <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only"
            onChange={(e) => elegir(e.target.files?.[0] ?? null)} />
          <strong>{archivo ? archivo.name : "Arrastra aquí tu foto o haz clic para elegirla"}</strong>
          <span className="pista">JPEG, PNG o WebP, hasta 5 MB. Las fotos HEIC del iPhone hay que convertirlas a JPEG.</span>
        </label>
        <label className="btn primary camara" onClick={() => { void sens.activar(); }}>
          📷 Tomar foto con la cámara
          <input type="file" accept="image/*" capture="environment" className="sr-only"
            onChange={(e) => deCamara(e.target.files?.[0] ?? null)} />
        </label>
        {sens.activos && (
          <p className="pista sensores" aria-live="polite">
            {sens.rumbo != null ? `🧭 ${sens.rumbo}° (${direccion(sens.rumbo)}) · ${sens.altura}° sobre el horizonte` : "🧭 buscando la brújula…"}
            {" · "}{sens.lat != null ? `📍 GPS ±${sens.precision} m` : "📍 buscando GPS…"}
          </p>
        )}
        {sens.error && <p className="pista">{sens.error}</p>}
        {lectura && <p className="pista">Al tomar la foto: {lectura.rumbo != null ? `apuntabas al ${direccion(lectura.rumbo)} (${lectura.rumbo}°), ${lectura.altura}° sobre el horizonte` : "sin brújula"}{lectura.lat != null ? " · con tu ubicación GPS" : ""}.</p>}
        <p className="pista" style={{ marginTop: 10 }}>
          ¿No tienes una a la mano? Prueba con un ejemplo (fotos sintéticas, dibujadas por SothiX):{" "}
          {EJEMPLOS.map((x) => <button key={x.archivo} className="chip boton-chip" onClick={() => ejemplo(x.archivo)}>{x.texto}</button>)}
        </p>

        {faltan.length > 0 && (
          <div className="faltan" role="group" aria-label="Datos que faltan">
            <p style={{ margin: 0 }}>La foto no trae {faltan.map((f) => (f === "fecha" ? "la fecha y la hora" : "el lugar")).join(" ni ")}. Escríbelos:</p>
            {faltan.includes("fecha") && (
              <label className="campo">Fecha y hora (hora local)
                <input type="datetime-local" value={fecha} onChange={(e) => setFecha(e.target.value)} required />
              </label>
            )}
            {faltan.includes("lugar") && (
              <label className="campo">Lugar más cercano
                <select value={lugar} onChange={(e) => setLugar(e.target.value)} required>
                  <option value="">Elige un lugar…</option>
                  {(lugares.datos ?? []).map((l) => <option key={l.id} value={l.id}>{l.nombre} · {l.estado}</option>)}
                </select>
              </label>
            )}
          </div>
        )}

        <label className="consentimiento">
          <input type="checkbox" checked={guardar} onChange={(e) => setGuardar(e.target.checked)} />
          Guardar mi observación (sin la foto) para el mapa de cielos de México
        </label>
        <div className="fila-botones">
          <button className="btn primary" onClick={analizar} disabled={!archivo || esperando}>{esperando ? "Analizando…" : "Analizar mi cielo"}</button>
        </div>
        {error && <p className="aviso" role="alert">{error}</p>}
      </section>

      {r && <Resultado r={r} usoCelular={usoCelular} altura={lectura?.altura ?? null} />}
      <CielosDeMexico />
    </>
  );
}

function Resultado({ r, usoCelular, altura }: { r: ResultadoCielo; usoCelular: boolean; altura: number | null }) {
  const { metadatos: md, cielo: c, foto: f, oscuridad: o } = r;
  const destacadas = c.constelaciones.filter((x) => x.destacada);
  const otras = c.constelaciones.filter((x) => !x.destacada);
  return (
    <section aria-live="polite" style={{ marginTop: 18 }}>
      <p className="resumen-cielo">{r.resumen}</p>
      {r.guardada && <p className="pista">{r.guardada.ok
        ? `Observación guardada sin la foto, en ${fmt(r.guardada.lat ?? 0, 2)}, ${fmt(r.guardada.lon ?? 0, 2)} (redondeado a ~1 km). ¡Gracias!`
        : r.guardada.motivo}</p>}
      <div className="grid tarjetas-cielo">
        <article className="glass card">
          <div className="cabecera"><h2>¿Dónde y cuándo?</h2></div>
          <dl className="datos-cielo">
            <dt>Fecha</dt><dd>{fechaLocal(md.fecha)}</dd>
            <dt>Lugar</dt><dd>{fmt(md.lat, 3)}°, {fmt(md.lon, 3)}°{md.alt_m != null ? ` · ${fmt(md.alt_m, 0)} m` : ""}</dd>
            <dt>Origen</dt><dd>{(usoCelular ? ORIGEN_CELULAR : ORIGEN)[md.origen] ?? md.origen}</dd>
            {md.camara && <><dt>Cámara</dt><dd>{md.camara}</dd></>}
            {md.rumbo != null && <><dt>Apuntaba</dt><dd>{fmt(md.rumbo, 0)}° ({md.rumbo_origen === "celular" ? "brújula del celular" : "brújula, de la foto"}){md.rumbo_origen === "celular" && altura != null ? ` · ${altura}° sobre el horizonte` : ""} · campo de {fmt(md.campo_deg, 0)}°</dd></>}
            <dt>Momento</dt><dd><span className="chip">{c.fase}</span></dd>
            <dt>Sol</dt><dd>{c.sol.alt > 0 ? `${fmt(c.sol.alt)}° sobre el horizonte` : `${fmt(-c.sol.alt)}° bajo el horizonte`}, hacia el {c.sol.direccion}</dd>
            <dt>Luna</dt><dd>{c.luna.sobre_horizonte ? `${fmt(c.luna.alt)}° de altura, hacia el ${c.luna.direccion}` : "bajo el horizonte"} · iluminada al {Math.round(c.luna.iluminacion * 100)} %</dd>
          </dl>
          <Tecnico titulo="¿Cómo se calcula?">
            <p className="pista">Los celulares guardan dentro de la foto la fecha, la zona horaria y el GPS (EXIF). Con eso, astropy convierte la posición fija de cada objeto en el cielo a altura y dirección para ese instante y lugar, sin internet. Si el Sol está más de 18° bajo el horizonte es noche astronómica. Con el botón de cámara, el celular aporta además su GPS, su hora y hacia dónde apuntaba: la brújula y el giroscopio dan tres ángulos y una matriz de rotación los convierte en el rumbo y la altura de la cámara de atrás.</p>
          </Tecnico>
        </article>

        <article className="glass card">
          <div className="cabecera"><h2>¿Qué hay arriba?</h2></div>
          {c.fase_clave === "dia" && <p className="pista">Es de día: estas constelaciones están sobre el horizonte, pero la luz del Sol no deja verlas.</p>}
          <p style={{ marginBottom: 6 }}>{c.constelaciones.length} constelaciones sobre el horizonte{c.rumbo != null ? "; resaltadas las que caen en la dirección de tu foto" : ""}:</p>
          <div className="constelaciones">
            {[...destacadas, ...otras].slice(0, 24).map((x) => (
              <span key={x.abrev} className={`chip ${x.en_tu_direccion ? "en-foto" : ""}`} title={`${fmt(x.alt, 0)}° de altura, hacia el ${x.direccion}`}>
                {x.nombre}{x.en_tu_direccion ? " · en tu foto" : ""}
              </span>
            ))}
          </div>
          {c.aviso_constelaciones && <p className="aviso">{c.aviso_constelaciones}</p>}
          <h3 className="sub-cielo">Objetos de SothiX sobre ti</h3>
          {c.objetos.length === 0 ? <p className="pista">Ninguno de los objetos de SothiX estaba sobre el horizonte.</p> : (
            <ul className="objetos-cielo">
              {c.objetos.slice(0, 8).map((x, k) => (
                <li key={`${x.nombre}-${k}`}>
                  {x.id ? <Link to={`/candidato/${x.id}`} className="mono">{x.nombre}</Link> : <strong>{x.nombre}</strong>}
                  {" · "}{x.tipo} · {fmt(x.alt, 0)}° hacia el {x.direccion}{x.en_tu_direccion ? " · en tu foto" : ""}
                </li>
              ))}
            </ul>
          )}
          <p className="pista">{c.objetos_resumen.sobre_horizonte} de {c.objetos_resumen.total} objetos estaban arriba. Los cuásares y agujeros negros <strong>están ahí aunque tu cámara no los vea</strong>: son demasiado débiles para un celular.</p>
          {r.aviso_objetos && <p className="aviso">{r.aviso_objetos}</p>}
        </article>

        <article className="glass card">
          <div className="cabecera"><h2>¿Qué tan oscuro está tu cielo?</h2></div>
          <img className="foto-marcada" src={f.imagen_marcada} alt={`Tu foto con ${f.n_estrellas} estrellas detectadas marcadas con círculos`} />
          <p><strong>{f.n_estrellas}</strong> estrellas detectadas · fondo {fmt(f.brillo_fondo, 2)} (0 negro, 1 blanco) · {f.aspecto}</p>
          {o.aplica && o.indice != null ? (
            <>
              <Medidor valor={o.indice} etiqueta="Índice de cielo oscuro" />
              <p style={{ marginTop: 6 }}>{o.mensaje}</p>
            </>
          ) : <p className="aviso">{o.mensaje}</p>}
          {!o.coincide && <p className="aviso" role="note">{o.nota}</p>}
          <Tecnico titulo="Ver la lógica difusa">
            <p className="pista">Cada medida pertenece «un poco» a varios conjuntos (de 0 a 1). Las reglas que se cumplen votan con esa fuerza y el índice es su promedio ponderado.</p>
            <div className="pertenencias">
              {(["estrellas", "brillo"] as const).map((g) => (
                <div key={g}>
                  <p className="pista" style={{ margin: "6px 0 2px" }}>{g === "estrellas" ? "Estrellas" : "Brillo del fondo"}</p>
                  {Object.entries(o.pertenencias[g]).map(([k, v]) => (
                    <div key={k} className="pertenencia"><span>{k}</span><Medidor valor={v} etiqueta={`${k}: ${fmt(v, 2)}`} /><span className="mono">{fmt(v, 2)}</span></div>
                  ))}
                </div>
              ))}
            </div>
            <ol className="trace">{o.reglas.map((x) => <li key={x.regla}>{x.regla} (fuerza {fmt(x.fuerza, 2)})</li>)}</ol>
          </Tecnico>
          <Tecnico titulo="Ver cómo se encontraron las estrellas">
            <p className="pista">Se redujo la foto de {f.tamano_original.join("×")} a {f.tamano_analisis.join("×")} px, se restó el brillo del fondo, se midió el ruido (σ = {fmt(f.ruido_sigma, 4)}) y se marcó todo lo que pasa de 5σ. De {f.manchas} manchas se descartaron {f.rechazadas.grandes} grandes (Luna, focos), {f.rechazadas.alargadas} alargadas y {f.rechazadas.varios_picos} con varios picos (nubes).</p>
            <ul className="pista">{f.razones.map((x) => <li key={x}>{x}</li>)}</ul>
          </Tecnico>
        </article>
      </div>
      {r.notas.length > 0 && <ul className="notas-cielo">{r.notas.map((x) => <li key={x}>{x}</li>)}</ul>}
      <ComoLeer titulo="Lo que esta herramienta no hace">
        <ul style={{ margin: "6px 0 0" }}>{[...r.limites, ...(md.rumbo_origen === "celular" ? [LIMITE_BRUJULA] : [])].map((x) => <li key={x}>{x}</li>)}</ul>
      </ComoLeer>
    </section>
  );
}

function CielosDeMexico() {
  const { datos } = useApi<Resumen>("/tu-cielo/observaciones?n=20");
  if (!datos || datos.total === 0) return null;
  const orden = ["urbano", "suburbano", "rural", "muy oscuro"];
  return (
    <section className="glass card" style={{ marginTop: 18 }}>
      <div className="cabecera"><h2>Cielos de México</h2></div>
      <p className="muted">{datos.total} observaciones ciudadanas guardadas (sin fotos, con el lugar redondeado a ~1 km):</p>
      <div className="constelaciones">{orden.filter((k) => datos.por_categoria[k]).map((k) => <span key={k} className="chip">{k}: {datos.por_categoria[k]}</span>)}</div>
    </section>
  );
}
