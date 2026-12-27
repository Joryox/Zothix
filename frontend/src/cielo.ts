/**
 * Lo que comparten el planetario y «Apuntar»: qué responde GET /cielo y las cuentas con direcciones.
 *
 * Una dirección del cielo es un vector de largo 1. En el marco del lugar sus tres partes son (este, norte, arriba); en el
 * del cielo salen de la ascensión recta y la declinación. El servidor manda la matriz que pasa de un marco al otro.
 */
export type V3 = [number, number, number];
export interface EstrellaCat { hip: number; ra: number; dec: number; magnitud: number; color_bv: number; nombre: string | null; constelacion: string }
export interface ConstCat { abreviatura: string; nombre: string; ra_etiqueta: number; dec_etiqueta: number; rango: number }
export interface Catalogo { estrellas: EstrellaCat[]; constelaciones: ConstCat[]; lineas: [string, number, number][] }
export interface Cuerpo {
  nombre: string; alt: number; az: number; magnitud?: number; iluminacion?: number; fase_lunar?: string; como_verlo?: string;
}
/** GET /cielo. `declinacion` son los grados entre el norte que marca una brújula y el verdadero (positivos hacia el este). */
export interface CieloAhora {
  momento: string; fase: string | null; fase_clave: string | null; sol: Cuerpo; luna: Cuerpo; planetas: Cuerpo[]; local_a_cielo: number[][]; declinacion: number;
}

export const RAD = Math.PI / 180;
export const punto = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cruz = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const unitario = (a: V3): V3 => { const n = Math.hypot(...a) || 1; return [a[0] / n, a[1] / n, a[2] / n]; };
/** Grados entre dos direcciones. */
export const separacion = (a: V3, b: V3) => Math.acos(Math.max(-1, Math.min(1, punto(a, b)))) / RAD;
export const deRaDec = (ra: number, dec: number): V3 => [Math.cos(dec * RAD) * Math.cos(ra * RAD), Math.cos(dec * RAD) * Math.sin(ra * RAD), Math.sin(dec * RAD)];
export const deAltAz = (alt: number, az: number): V3 => [Math.sin(az * RAD) * Math.cos(alt * RAD), Math.cos(az * RAD) * Math.cos(alt * RAD), Math.sin(alt * RAD)];
export const aAltAz = (v: V3) => ({ alt: Math.asin(Math.max(-1, Math.min(1, v[2]))) / RAD, az: (Math.atan2(v[0], v[1]) / RAD + 360) % 360 });
/** Del cielo al lugar: l = Mᵀ·s (M tiene como columnas el este, el norte y el «arriba» del lugar). */
export const aLocal = (M: number[][], s: V3): V3 => [
  M[0][0] * s[0] + M[1][0] * s[1] + M[2][0] * s[2], M[0][1] * s[0] + M[1][1] * s[1] + M[2][1] * s[2], M[0][2] * s[0] + M[1][2] * s[1] + M[2][2] * s[2]];

/** Color aproximado de una estrella según su índice B−V (negativo azul, positivo rojo). */
export const colorEstrella = (bv: number) => (bv < 0 ? "#b5d0ff" : bv < 0.4 ? "#f4f7ff" : bv < 0.8 ? "#fff3d1" : bv < 1.3 ? "#ffd9a8" : "#ffbb88");

/** /planetario?fecha=2026-12-28T21:00 y /apuntar?fecha=… abren el cielo de ese momento (hora del lugar); sin fecha, el de ahora. */
export function fechaDeLaDireccion(): string | null {
  const f = new URLSearchParams(window.location.search).get("fecha");
  return f && /^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(f) ? f : null;
}

/** La hora de este aparato con su zona: «2026-12-27T00:10:05-06:00». Así el servidor la entiende igual en todo el país. */
export function ahoraConZona(d = new Date()): string {
  const zona = -d.getTimezoneOffset(), dos = (n: number) => String(Math.floor(Math.abs(n))).padStart(2, "0");
  return new Date(d.getTime() + zona * 60000).toISOString().slice(0, 19) + (zona < 0 ? "-" : "+") + `${dos(zona / 60)}:${dos(zona % 60)}`;
}
