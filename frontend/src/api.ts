// Comunicación con el servidor (la API de Django en /api/v1). El navegador solo pide y dibuja: todo el cálculo
// (separar el cielo, encontrar y reconocer las estrellas, calcular planetas) ocurre en el servidor.

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string, public datos: unknown) { super(mensaje); }
}

async function respuesta<T>(r: Response): Promise<T> {
  if (!r.ok) {
    let cuerpo: unknown = null;
    try { cuerpo = await r.json(); } catch { /* sin cuerpo */ }
    const detalle = (cuerpo as { detail?: unknown } | null)?.detail;
    throw new ErrorApi(r.status, typeof detalle === "string" ? detalle : `Error ${r.status}`, cuerpo);
  }
  return r.json() as Promise<T>;
}

export async function obtener<T>(ruta: string): Promise<T> {
  return respuesta<T>(await fetch(`/api/v1${ruta}`, { credentials: "same-origin" }));
}

/** Escrituras: siempre con la cabecera propia X-SothiX (defensa contra peticiones de otros sitios). */
export async function enviar<T>(ruta: string, cuerpo?: unknown, metodo = "POST"): Promise<T> {
  return respuesta<T>(await fetch(`/api/v1${ruta}`, {
    method: metodo, credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-SothiX": "1" },
    body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
  }));
}

/** Envío de archivos (multipart). Sin Content-Type: el navegador pone el separador. */
export async function enviarArchivos<T>(ruta: string, datos: FormData, corte?: AbortSignal): Promise<T> {
  return respuesta<T>(await fetch(`/api/v1${ruta}`, {
    method: "POST", credentials: "same-origin", headers: { "X-SothiX": "1" }, body: datos, signal: corte,
  }));
}

// ---------------------------------------------------------------- cuando algo falla

const SIN_SERVICIO = [502, 503, 504];   // lo que responde Caddy mientras la API se enciende o se actualiza
/** ¿Vale la pena volver a pedirlo? Sí, si se cortó la red (fetch no trae respuesta) o el sistema se está actualizando. */
const esPasajera = (e: unknown) => !(e instanceof ErrorApi) || SIN_SERVICIO.includes(e.estado);

/** Espera unos segundos; si el aparato se quedó sin internet, hasta que vuelva (medio minuto como máximo). */
function esperarRed(ms: number): Promise<void> {
  return new Promise((listo) => {
    if (navigator.onLine !== false) { setTimeout(listo, ms); return; }
    const fin = () => { clearTimeout(limite); window.removeEventListener("online", fin); setTimeout(listo, ms); };
    const limite = setTimeout(fin, 30000);
    window.addEventListener("online", fin);
  });
}

/** Hace la petición, pero la suelta si el aparato se queda sin señal: si no, el navegador esperaría sin decir nada. */
async function mientrasHayaRed<T>(pedir: (corte: AbortSignal) => Promise<T>): Promise<T> {
  const corte = new AbortController();
  const soltar = () => corte.abort();
  window.addEventListener("offline", soltar);
  try { return await pedir(corte.signal); }
  finally { window.removeEventListener("offline", soltar); }
}

/** Hace la petición y, si falla por algo pasajero, la repite una vez sin preguntar. */
export async function conReintento<T>(pedir: (corte: AbortSignal) => Promise<T>, avisar: () => void, ms = 3000): Promise<T> {
  try { return await mientrasHayaRed(pedir); }
  catch (e) {
    if (!esPasajera(e)) throw e;
    avisar();
    await esperarRed(ms);
    return mientrasHayaRed(pedir);
  }
}

/** Qué pasó, en palabras. */
export function explicarFalla(e: unknown): string {
  if (!(e instanceof ErrorApi)) {
    return navigator.onLine === false ? "No hay internet. Tu foto sigue aquí: cuando vuelva la señal, toca «Intentar otra vez»."
      : "Se cortó la conexión. Tu foto sigue aquí: toca «Intentar otra vez».";
  }
  if (e.estado === 413) return "La foto pesa más de 15 MB. Elige una más ligera.";
  if (SIN_SERVICIO.includes(e.estado)) return "El sistema se está actualizando. Tu foto sigue aquí: espera un minuto y toca «Intentar otra vez».";
  if (e.estado >= 500) return "Algo falló en el servidor. Tu foto sigue aquí: toca «Intentar otra vez».";
  return e.message;
}

/** Las dos materias del proyecto: Inteligencia artificial y Visión por computadora y machine learning. */
export type MateriaClave = "IA" | "VCML";

// ---------------------------------------------------------------- tipos de la respuesta del análisis

export type Punto = [number, number];
export interface Metadatos {
  fecha: string | null; lat: number | null; lon: number | null; rumbo: number | null; altura: number | null;
  giro: number | null; camara: string | null; origen: string; campo_deg: number | null; focal_35mm: number | null;
}
export interface Paso { n: number; titulo: string; verbo: "Ve" | "Reconoce" | "Explica"; segundos: number; modulos: string[]; resumen: string; datos: Record<string, unknown> }
export interface EstrellaCapa { hip: number; x: number; y: number; magnitud: number; color_bv: number; nombre: string | null; designacion: string | null }
export interface Capas {
  lineas: { constelacion: string; tramos: Punto[][] }[];
  constelaciones: { abreviatura: string; nombre: string; x: number; y: number; rango: number }[];
  estrellas: EstrellaCapa[];
  horizonte: Punto[][] | null;
  cardinales: { texto: string; x: number; y: number }[];
}
export interface Regla { regla: string; conclusion: string; fuerza: number }
export interface Calidad {
  aplica: boolean; indice: number | null; categoria: string | null; mensaje: string; notas: string[];
  entrada: { brillo_fondo: number; magnitud_limite: number };
  pertenencias: { alcance: Record<string, number>; fondo: Record<string, number> }; reglas: Regla[];
  calibracion: { magnitud: number; cero: number; dispersion: number; estrellas_calibracion: number } | null;
}
export interface Planeta {
  nombre: string; clave: string; ra: number; dec: number; magnitud: number; constelacion: string; como_verlo: string;
  alt?: number; az?: number; direccion?: string; sobre_horizonte?: boolean; se_ve: boolean | null;
  distancia_ua: number; distancia_luz_min: number; diametro_arcseg: number; iluminacion: number;
  inclinacion_anillos: number | null;
}
export interface Cuerpos {
  momento: string; fase: string | null; fase_clave: string | null; planetas: Planeta[];
  luna: { iluminacion: number; fase_lunar: string; alt?: number; direccion?: string; sobre_horizonte?: boolean; constelacion: string };
  sol: { alt?: number };
}
/** La Luna, el Sol o un planeta: `visto` separa lo que el sistema vio en la foto de lo que solo calculó. */
export interface Astro {
  clave: string; nombre: string; visto: boolean; certeza: string | null; x: number; y: number; radio: number | null;
  separacion: number | null;
}
/** Si la luz grande de la foto es la Luna o el Sol, y cómo lo supo (sothix/services/ia/cuerpos.py). */
export interface RespuestaLuz {
  regla: number; respuesta: "es" | "casi seguro" | "parece" | "no es" | "no cuadra"; titulo: string; detalle: string | null;
  porque: string; pregunta: string | null;
}
/** Qué es una constelación o un planeta. Solo llegan las que ya aprobó una persona. */
export interface Ficha { clave: string; nombre: string; que_es: string; como_encontrarla: string; dato: string; fuente: string; fuente_url: string }
/** Lo que el servidor explica de la foto (sothix/services/ia/explicacion.py). */
export interface Explicacion {
  que_ves: string[]; oscuridad: string | null; aviso: string | null; lo_que_si_se: string[]; como_lo_supe: string | null;
  pregunta: string | null; consejos: { texto: string; medido: string }[]; ficha: Ficha | null;
}
export interface Recomendada {
  clave: string; nombre: string; tipo: "luna" | "planeta" | "constelación" | "estrella"; constelacion: string | null;
  frase: string; que_es: string; donde: string; porque: string; ficha: Ficha | null;
  puntaje: number; regla: number; reglas: { regla: number; si: string; fuerza: number; valor: number }[];
  facil: boolean; alt: number; az: number; ra: number; dec: number; flecha: number[] | null;
}
/** Qué buscar esta noche: las recomendaciones del sistema experto (recomendacion.py). Es lo que responde /esta-noche. */
export interface Noche {
  momento: string; es_ahora: boolean; oscurece: boolean; cuando: string; lugar: string | null; lugar_supuesto: boolean;
  nota: string | null; luz: number; probados: number; lista: Recomendada[];
}
export interface EstrellaReconocida { hip: number; nombre: string; constelacion: string; magnitud: number; x: number; y: number; error_px: number }
export interface Resultado {
  id: number; imagen: string; ancho: number; alto: number; metadatos: Metadatos; pasos: Paso[];
  reconocida: boolean; modo: string; mensaje: string; capas: Capas | null; calidad: Calidad | null;
  cuerpos: Cuerpos | null; luna: RespuestaLuz | null; sol: RespuestaLuz | null; astros: Astro[];
  constelaciones: { abreviatura: string; nombre: string; estrellas: number }[];
  estrellas: EstrellaReconocida[];
  centro: { ra: number; dec: number; constelacion: string; constelacion_nombre: string; angulo_norte: number } | null;
  explicacion: Explicacion; recomendacion: Noche;
  guardado: { id: number; foto: false; lugar: boolean; tablas: { tabla: string; filas: number }[] };
  segundos: number;
}
export interface Lugar { id: string; nombre: string; estado: string; lat: number; lon: number; elev: number; zona: string }

// ---------------------------------------------------------------- fotos de entrenamiento y modelos

export interface FotoEntrenamiento {
  id: number; archivo: string; fuente: string; autor: string; licencia: string; url_origen: string; escena: string;
  grupo: string; conjunto: string; ancho: number; alto: number; revisada: string | null; revisada_por: string | null;
  bloques: number | null; imagen: string;
  rumbo: number | null; altura: number | null; giro: number | null; fecha_foto: string | null;
}
export interface FichaFoto extends FotoEntrenamiento { filas: number; columnas: number; bloque: number; cielo: number[][] }
export interface Metricas {
  exactitud: number; precision: number; sensibilidad: number; f1: number; iou: number; matriz: number[][];
  por_escena?: Record<string, { fotos: number; exactitud: number; iou: number }>; sin_limpieza?: Metricas;
  segundos_por_foto?: number; en_entrenamiento?: { exactitud: number; iou: number };
  validacion?: { exactitud: number; vueltas: number[] };
}
export interface Modelo {
  id: number; tipo: string; nombre: string; version: number; creado: string; exactitud: number; iou: number;
  precision: number; sensibilidad: number; fotos_entrenamiento: number; fotos_prueba: number; metricas: Metricas; activo: boolean;
}

export const ESCENAS: Record<string, string> = {
  despejado: "Cielo despejado", techo: "Con techos", arboles: "Con árboles",
  edificios: "Con edificios, postes o focos", nubes: "Con nubes", otra: "Otra",
};
