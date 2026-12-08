export async function obtener<T>(ruta: string): Promise<T> {
  const r = await fetch(`/api/v1${ruta}`, { credentials: "same-origin" });
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json() as Promise<T>;
}

/** Escrituras: siempre con la cabecera propia X-SothiX (defensa contra peticiones de otros sitios). */
export async function enviar<T>(ruta: string, cuerpo?: unknown): Promise<T> {
  const r = await fetch(`/api/v1${ruta}`, {
    method: "POST", credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-SothiX": "1" },
    body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
  });
  if (!r.ok) {
    let msg = `${r.status}`;
    try { msg = (await r.json()).detail ?? msg; } catch { /* sin cuerpo */ }
    throw new Error(String(msg));
  }
  return r.json() as Promise<T>;
}

/** Error de la API con su código y su cuerpo (por ejemplo, el 422 de «Mira tu cielo» trae `faltan`). */
export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string, public datos: unknown) { super(mensaje); }
}

/** Envío de archivos (multipart). Sin Content-Type: el navegador pone el separador; con la cabecera X-SothiX. */
export async function enviarArchivos<T>(ruta: string, datos: FormData): Promise<T> {
  const r = await fetch(`/api/v1${ruta}`, {
    method: "POST", credentials: "same-origin", headers: { "X-SothiX": "1" }, body: datos,
  });
  if (!r.ok) {
    let cuerpo: unknown = null;
    try { cuerpo = await r.json(); } catch { /* sin cuerpo */ }
    const detalle = (cuerpo as { detail?: unknown } | null)?.detail;
    throw new ErrorApi(r.status, typeof detalle === "string" ? detalle : `${r.status}`, cuerpo);
  }
  return r.json() as Promise<T>;
}

export type MateriaClave = "IA" | "VCML";
export interface Clase { codigo: string | null; es: string; que_es: string }
export interface Resumen { objetos: number; detecciones: number; candidatos_pendientes: number; descartados: number; revisados: number; por_survey?: Record<string, number> }
export type Survey = "ZTF" | "Rubin";
export interface Candidato {
  id: number; oid: string; survey?: Survey; ra: number; dec: number; observaciones: number; prioridad: number; prioridad_frase: string;
  p_real: number; p_real_frase: string; anomalia: number | null; anomalia_frase: string; banderas: string[];
  clase: Clase; resumen: string; estado: string;
}
export interface Detalle extends Candidato {
  nombre_explicado: string; anio_deteccion: string | null; nota_survey?: string;
  razonamiento: { frases: string[]; traza: string[]; posterior: number | null; difusa: Record<string, number>; familia: string | null };
  curva: { mjd: number; mag: number | null; err: number | null; banda: string }[];
  curva_descripcion: string[] | null;
  modelos: { modelo: string; codigo: string; materia: MateriaClave; salida: string | null; puntaje: number }[];
  broker: { clasificador: string; codigo: string; clase: string; probabilidad: number }[];
  broker_resumen: string | null;
  recortes: Record<string, { nombre: string; detalle: string }>;
  revisiones: { estado: string; comentario: string | null; por: string; cuando: string }[];
  aviso: string;
}
export interface Paso { n: number; materia: MateriaClave; titulo: string; texto: string; datos: Record<string, unknown> }
export interface Recorrido { candidato_id: number; oid: string; clase: Clase; pasos: Paso[] }
export interface PuntoCielo { id: number; oid: string; survey?: Survey; ra: number; dec: number; prioridad: number; prioridad_frase: string; clase: string; en_plan: boolean }
export interface Observatorio { id: number; nombre: string; zona: string }
export interface Plan {
  noche: string; observatorio: string; zona: string; explicacion: string; inicio_noche: string | null; fin_noche: string | null;
  parametros: Record<string, number | boolean | string>;
  items: { candidato_id: number; oid: string; inicio_utc: string; fin_utc: string; inicio_local: string; fin_local: string;
           altitud_deg: number; sep_luna_deg: number; prioridad: number; clase: string }[];
}
export interface Modelo {
  id: number; codigo: string; nombre: string; que_hace: string; materia: MateriaClave; tarea: string; linea_base: boolean;
  principal: boolean; metricas: Record<string, unknown>;
}
export interface Vocab {
  materias: Record<MateriaClave, { nombre: string; corto: string }>;
  nombre_objeto: string; metricas: Record<string, string>;
  glosario: { t: string; d: string }[]; clases: Record<string, { es: string; que_es: string }>;
}
export interface RetoItem { oid: string; etiqueta: "real" | "falso"; p_red: number; red_dice: "real" | "falso" }
