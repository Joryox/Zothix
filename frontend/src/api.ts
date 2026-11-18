export async function obtener<T>(ruta: string): Promise<T> {
  const r = await fetch(`/api/v1${ruta}`);
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json() as Promise<T>;
}
export interface Resumen { objetos: number; detecciones: number; candidatos_pendientes: number; descartados: number }
export interface Candidato {
  id: number; oid: string; ra: number; dec: number; n_det: number; prioridad: number; p_real: number;
  anomalia: number | null; banderas: string[]; clase_broker: string | null;
}
export interface Detalle extends Candidato {
  razonamiento: { traza: string[]; posterior: number; difusa: Record<string, number> };
  curva: { mjd: number; mag: number | null; err: number | null; banda: string }[];
  modelos: { modelo: string; etiqueta: string | null; puntaje: number }[];
  broker: { clasificador: string; clase: string; probabilidad: number }[];
  aviso: string;
}
export interface Observatorio { id: number; nombre: string }
export interface Plan {
  noche: string; parametros: Record<string, number | boolean>;
  items: { candidato_id: number; oid: string; inicio_utc: string; fin_utc: string; altitud_deg: number; sep_luna_deg: number; prioridad: number }[];
}
export interface Modelo { id: number; nombre: string; tarea: string; linea_base: boolean; metricas: Record<string, number | number[][] | string[]> }
