import { useState, type DragEvent } from "react";
import { Link } from "react-router-dom";
import { ErrorApi, enviarArchivos } from "../api";
import { Medidor, Titulo } from "../components/ui";
import { useApi } from "../hooks";
import { direccion, useSensores, type Lectura } from "../sensores";
import "../styles/tu_cielo.css";

interface Lugar { id: string; nombre: string; estado: string }
interface Arriba { id?: number; nombre: string; tipo?: string; alt: number; direccion: string; en_tu_direccion: boolean | null }
interface Horarios { sale: string | null; culmina: string | null; culmina_alt: number | null; se_oculta: string | null }
interface Planeta extends Horarios {
  nombre: string; constelacion: string; alt: number; direccion: string; sobre_horizonte: boolean; se_ve: boolean; como_verlo: string;
  en_tu_direccion: boolean | null; magnitud: number; distancia_ua: number; distancia_luz_min: number; diametro_arcseg: number;
  iluminacion: number; ra_h: number; dec_deg: number; elongacion_sol: number; inclinacion_anillos: number | null;
}
/** Todo lo que cae dentro del cuadro de la foto (solo si el celular dio la brújula). */
interface EnTuFoto { constelaciones: string[]; planetas: string[]; luna: boolean; sol: boolean | null; objetos: string[]; n_objetos: number }
/** Lo que esta página usa de la respuesta de POST /api/v1/tu-cielo. */
interface ResultadoCielo {
  resumen: string; aviso_objetos: string | null;
  guardada: { ok: boolean; lat?: number; lon?: number; motivo?: string } | null;
  metadatos: { fecha: string; rumbo: number | null; altura: number | null; rumbo_origen: "exif" | "celular" | null };
  cielo: { fase: string; fase_clave: "dia" | "crepusculo" | "noche";
    luna: Horarios & { alt: number; iluminacion: number; direccion: string; sobre_horizonte: boolean; constelacion?: string; en_tu_direccion?: boolean | null };
    planetas?: Planeta[]; en_tu_foto?: EnTuFoto | null;  // opcionales: una API anterior a 5.0 no los manda
    constelaciones: Arriba[]; objetos: Arriba[]; aviso_constelaciones: string | null };
  foto: { n_estrellas: number; imagen_marcada: string };
  oscuridad: { aplica: boolean; indice: number | null; categoria: string | null; mensaje: string; coincide: boolean; nota: string | null };
}
/** Los tres 422 posibles: faltan datos (`faltan`), no es el cielo (`no_es_cielo`) o validación (solo `detail`). */
interface Rechazo { faltan?: string[]; no_es_cielo?: boolean; razones?: string[] }

const EJEMPLOS = [
  { archivo: "noche_tesh.jpg", texto: "Noche en Huixquilucan" },
  { archivo: "dia_cdmx.jpg", texto: "De día en la CDMX" },
  { archivo: "sin_datos.jpg", texto: "Sin metadatos (como por WhatsApp)" },
];
const ahoraLocal = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };
const fmt = (n: number, d = 1) => n.toLocaleString("es-MX", { maximumFractionDigits: d, minimumFractionDigits: d });
const horas = (h: number) => `${Math.floor(h)} h ${Math.round((h % 1) * 60)} min`;
/** «sale 13:48 · culmina 19:52 (71°) · se oculta 01:54 (mañana)» con lo que haya. */
const horario = (x: Horarios) => [x.sale && `sale ${x.sale}`, x.culmina && `culmina ${x.culmina}${x.culmina_alt != null ? ` (${fmt(x.culmina_alt, 0)}°)` : ""}`,
  x.se_oculta && `se oculta ${x.se_oculta}`].filter(Boolean).join(" · ");

/** La hora tal como la vio la persona (la del lugar), sin convertirla a la zona del navegador. */
function fechaLocal(iso: string) {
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
  const [noCielo, setNoCielo] = useState<string[] | null>(null);  // razones, si la foto no parece el cielo
  const [faltan, setFaltan] = useState<string[]>([]);
  const [fecha, setFecha] = useState("");
  const [lugar, setLugar] = useState("");
  const [r, setR] = useState<ResultadoCielo | null>(null);
  const sens = useSensores();
  // Lo que midieron los sensores en el momento de tomar la foto (solo con la cámara del celular).
  const [lectura, setLectura] = useState<(Lectura & { momento: string }) | null>(null);

  const elegir = (f: File | null) => {
    setArchivo(f); setR(null); setError(null); setNoCielo(null); setFaltan([]); setFecha(""); setLugar(""); setLectura(null);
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
    if (lectura?.rumbo != null && lectura.altura != null) datos.append("altura", String(lectura.altura));
    if (gps) { datos.append("lat", String(lectura.lat)); datos.append("lon", String(lectura.lon)); }
    if (fecha) datos.append("fecha", fecha);
    else if (gps && lectura) datos.append("fecha", lectura.momento);
    if (lugar) datos.append("lugar", lugar);
    datos.append("guardar", guardar ? "true" : "false");
    setEsperando(true); setError(null); setNoCielo(null); setR(null);
    try {
      setR(await enviarArchivos<ResultadoCielo>("/tu-cielo", datos));
      setFaltan([]);
    } catch (e) {
      const cuerpo = e instanceof ErrorApi && e.estado === 422 ? (e.datos as Rechazo | null) : null;
      if (cuerpo?.no_es_cielo) setNoCielo(cuerpo.razones ?? []);
      else {
        if (cuerpo?.faltan?.length) setFaltan(cuerpo.faltan);
        setError((e as Error).message);
      }
    }
    setEsperando(false);
  };

  return (
    <>
      <Titulo titulo="Mira tu cielo">Sube o toma una foto del cielo. La foto nunca se guarda.</Titulo>

      <section className="glass card">
        <label className={`zona-foto ${arrastrando ? "encima" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setArrastrando(true); }} onDragLeave={() => setArrastrando(false)} onDrop={soltar}>
          <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only"
            onChange={(e) => elegir(e.target.files?.[0] ?? null)} />
          <strong>{archivo ? archivo.name : "Elige o arrastra una foto"}</strong>
          <span className="pista">JPEG, PNG o WebP (no HEIC), hasta 5 MB</span>
        </label>
        <label className="btn primary camara" onClick={() => { void sens.activar(); }}>
          Tomar foto con la cámara
          <input type="file" accept="image/*" capture="environment" className="sr-only"
            onChange={(e) => deCamara(e.target.files?.[0] ?? null)} />
        </label>
        {sens.activos && (
          <p className="pista" aria-live="polite">
            {sens.rumbo != null ? `🧭 ${sens.rumbo}° (${direccion(sens.rumbo)}) · ${sens.altura}° sobre el horizonte` : "🧭 buscando la brújula…"}
            {" · "}{sens.lat != null ? `📍 GPS ±${sens.precision} m` : "📍 buscando GPS…"}
          </p>
        )}
        {sens.error && <p className="pista">{sens.error}</p>}
        {lectura && <p className="pista">Al tomar la foto: {lectura.rumbo != null ? `apuntabas al ${direccion(lectura.rumbo)} (${lectura.rumbo}°), ${lectura.altura}° sobre el horizonte` : "sin brújula"}{lectura.lat != null ? " · con tu GPS" : ""}.</p>}
        <div className="ejemplos">
          <span className="pista">Ejemplos:</span>
          {EJEMPLOS.map((x) => <button key={x.archivo} className="btn chico" onClick={() => ejemplo(x.archivo)}>{x.texto}</button>)}
        </div>

        {faltan.length > 0 && (
          <div className="faltan" role="group" aria-label="Datos que faltan">
            <p>La foto no trae {faltan.map((f) => (f === "fecha" ? "la fecha y la hora" : "el lugar")).join(" ni ")}. Escríbelos:</p>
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
          Guardar mi observación (sin la foto) en el registro ciudadano de cielos de México
        </label>
        <Observaciones />
        <button className="btn primary" onClick={analizar} disabled={!archivo || esperando}>{esperando ? "Analizando…" : "Analizar mi cielo"}</button>
        {error && <p className="aviso" role="alert">{error}</p>}
      </section>

      {noCielo && (
        <section className="glass card no-cielo" role="alert">
          <h2>Esto no parece el cielo: apunta tu cámara hacia arriba</h2>
          {noCielo.length > 0 && <ul className="pista">{noCielo.map((x) => <li key={x}>{x}</li>)}</ul>}
          <label className="btn">
            Probar otra foto
            <input type="file" accept="image/*" className="sr-only" onChange={(e) => deCamara(e.target.files?.[0] ?? null)} />
          </label>
        </section>
      )}
      {r && <Resultado r={r} />}
    </>
  );
}

/** El resultado: una línea de resumen y tres bloques (momento, qué hay arriba y qué tan oscuro está). */
function Resultado({ r }: { r: ResultadoCielo }) {
  const { metadatos: md, cielo: c, foto: f, oscuridad: o } = r;
  const extensas = c.constelaciones.slice(0, 5);  // la API las ordena por la parte del cielo que ocupan
  const planetas = c.planetas ?? [];
  const foto = c.en_tu_foto ?? null;
  const sobrantes = foto ? Math.max(0, foto.constelaciones.length - 6) : 0;
  const enFoto = foto ? [...foto.constelaciones.slice(0, 6), ...(sobrantes ? [`${sobrantes} ${sobrantes === 1 ? "constelación más" : "constelaciones más"}`] : []),
    ...foto.planetas, ...(foto.luna ? ["la Luna"] : []), ...(foto.sol ? ["el Sol"] : []),
    ...(foto.n_objetos ? [`${foto.n_objetos} ${foto.n_objetos === 1 ? "objeto" : "objetos"} de SothiX`] : [])] : [];
  return (
    <section className="resultado" aria-live="polite">
      <p className="resumen-cielo">{r.resumen}</p>
      {r.guardada && <p className="pista">{r.guardada.ok
        ? `Observación guardada sin la foto, en ${fmt(r.guardada.lat ?? 0, 2)}, ${fmt(r.guardada.lon ?? 0, 2)} (~1 km). ¡Gracias!`
        : r.guardada.motivo}</p>}
      <div className="grid tres">
        <article className="glass card">
          <h2>Momento</h2>
          <p className="grande">{c.fase}</p>
          <p className="pista">{fechaLocal(md.fecha)}</p>
          <p>Luna: {c.luna.sobre_horizonte ? `a ${fmt(c.luna.alt, 0)}° hacia el ${c.luna.direccion}${c.luna.constelacion ? `, en ${c.luna.constelacion}` : ""}` : "bajo el horizonte"} · {Math.round(c.luna.iluminacion * 100)} % iluminada</p>
          {horario(c.luna) && <p className="pista">Horario de la Luna: {horario(c.luna)}</p>}
        </article>

        <article className="glass card">
          <h2>Arriba</h2>
          <p>{extensas.map((x) => x.nombre).join(" · ") || "Ninguna constelación sobre el horizonte."}</p>
          {c.fase_clave === "dia" && <p className="pista">De día están ahí, pero el Sol no deja verlos.</p>}
          {foto && md.rumbo != null && (
            <p><span className="muted">En tu foto, hacia el {direccion(md.rumbo)}{md.altura != null ? `, ${fmt(md.altura, 0)}° sobre el horizonte` : ""}:</span>{" "}
              {enFoto.length ? enFoto.join(" · ") : "nada destacado"}</p>
          )}
          {c.aviso_constelaciones && <p className="pista">{c.aviso_constelaciones}</p>}
          <h3>Planetas</h3>
          {planetas.length === 0 ? <p className="pista">Sin datos de planetas.</p> : (
            <ul className="objetos planetas">
              {planetas.map((p) => (
                <li key={p.nombre}>
                  <details>
                    <summary>
                      <strong>{p.nombre}</strong>
                      <span className="muted"> · {p.sobre_horizonte ? `${fmt(p.alt, 0)}° ${p.direccion}` : `bajo el horizonte${p.sale ? `, sale ${p.sale}` : ""}`} · brillo {fmt(p.magnitud)}
                        {p.sobre_horizonte ? ` · ${p.se_ve ? p.como_verlo : "no se ve ahora"}` : ""}{p.en_tu_direccion ? " · en tu foto" : ""}</span>
                    </summary>
                    <dl className="datos-planeta">
                      <dt>Constelación</dt><dd>{p.constelacion}</dd>
                      <dt>Posición</dt><dd>{fmt(p.alt, 1)}° de altura, al {p.direccion}</dd>
                      <dt>Horario</dt><dd>{horario(p) || "no sale en las próximas 24 h"}</dd>
                      <dt>Brillo</dt><dd>magnitud {fmt(p.magnitud)} ({p.como_verlo})</dd>
                      <dt>Distancia</dt><dd>{fmt(p.distancia_ua, 2)} UA · {p.distancia_luz_min >= 60 ? horas(p.distancia_luz_min / 60) : `${fmt(p.distancia_luz_min)} min`} luz</dd>
                      <dt>Tamaño</dt><dd>{fmt(p.diametro_arcseg)}″ de diámetro</dd>
                      <dt>Iluminado</dt><dd>{Math.round(p.iluminacion * 100)} % del disco</dd>
                      <dt>Posición celeste</dt><dd>AR {horas(p.ra_h)} · Dec {fmt(p.dec_deg)}°</dd>
                      {p.inclinacion_anillos != null && (<><dt>Anillos</dt><dd>vistos a {fmt(Math.abs(p.inclinacion_anillos))}° ({p.inclinacion_anillos < 0 ? "por el sur" : "por el norte"})</dd></>)}
                    </dl>
                  </details>
                </li>
              ))}
            </ul>
          )}
          <h3>Objetos de SothiX</h3>
          {c.objetos.length === 0 ? <p className="pista">Ninguno estaba sobre el horizonte.</p> : (
            <ul className="objetos">
              {c.objetos.slice(0, 3).map((x, k) => (
                <li key={`${x.nombre}-${k}`}>
                  {x.id ? <Link to={`/candidato/${x.id}`} className="mono">{x.nombre}</Link> : <strong>{x.nombre}</strong>}
                  <span className="muted"> · {x.tipo} · {fmt(x.alt, 0)}° {x.direccion}{x.en_tu_direccion ? " · en tu foto" : ""}</span>
                </li>
              ))}
            </ul>
          )}
          {r.aviso_objetos && <p className="pista">{r.aviso_objetos}</p>}
        </article>

        <article className="glass card">
          <h2>Tu cielo</h2>
          {o.aplica && o.indice != null ? (
            <>
              <p className="grande"><strong>{fmt(o.indice, 2)}</strong> · cielo {o.categoria}</p>
              <Medidor valor={o.indice} etiqueta="Índice de cielo oscuro" />
            </>
          ) : <p>{o.mensaje}</p>}
          <p>{f.n_estrellas} estrellas detectadas</p>
          {!o.coincide && o.nota && <p className="pista">{o.nota}</p>}
          <img className="foto-marcada" src={f.imagen_marcada} alt={`Tu foto con ${f.n_estrellas} estrellas detectadas marcadas con círculos`} />
        </article>
      </div>
      <p className="pista limites">
        Es una estimación, no una medición calibrada; los objetos de SothiX están ahí aunque tu cámara no los vea
        {md.rumbo_origen === "celular" ? "; la brújula puede fallar 10–20° cerca de metal" : ""}.
      </p>
    </section>
  );
}

/** Contador de las observaciones ciudadanas guardadas (sin fotos). */
function Observaciones() {
  const { datos } = useApi<{ total: number }>("/tu-cielo/observaciones?n=20");
  if (!datos?.total) return null;
  return <p className="pista">Ya hay {datos.total.toLocaleString("es-MX")} observaciones ciudadanas, sin fotos y con el lugar redondeado a ~1 km.</p>;
}
