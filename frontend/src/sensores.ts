import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Sensores del celular: brújula y giroscopio (orientación) y GPS (ubicación).
 *
 * El navegador da la orientación con tres ángulos (W3C DeviceOrientation): alfa (giro alrededor del eje vertical,
 * la brújula), beta (inclinación hacia adelante o atrás) y gama (inclinación hacia los lados). Con ellos se arma la
 * matriz de rotación R = Rz(alfa) · Rx(beta) · Ry(gama), que pasa del marco del celular al de la Tierra
 * (x = este, y = norte, z = arriba). La cámara de atrás mira hacia (0, 0, −1) en el marco del celular: R por ese
 * vector dice hacia dónde mira en el mundo. De ahí salen el rumbo (azimut), la altura sobre el horizonte y el giro
 * (cuánto está ladeada la foto respecto al horizonte), los mismos tres ángulos que usa el servidor (camara.py).
 */
type V = [number, number, number];
const punto = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cruz = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

export function orientacionCamara(alpha: number, beta: number, gamma: number, pantalla = 0): { rumbo: number; altura: number; giro: number } {
  const r = Math.PI / 180;
  const [cA, sA, cB, sB, cG, sG] = [Math.cos(alpha * r), Math.sin(alpha * r), Math.cos(beta * r), Math.sin(beta * r), Math.cos(gamma * r), Math.sin(gamma * r)];
  // Columnas de R = Rz(α)·Rx(β)·Ry(γ): los ejes x, y, z del celular vistos en (este, norte, arriba).
  const X: V = [cA * cG - sA * sB * sG, sA * cG + cA * sB * sG, -cB * sG];
  const Y: V = [-sA * cB, cA * cB, sB];
  const Z: V = [cA * sG + sA * sB * cG, sA * sG - cA * sB * cG, cB * cG];
  const adelante: V = [-Z[0], -Z[1], -Z[2]];
  // Si la pantalla está girada (horizontal), «derecha de la foto» es otro eje del celular.
  const t = pantalla * r;
  // Con la pantalla girada 90° a la izquierda (ángulo 90), la derecha de la foto es el −y del celular.
  const derecha: V = [X[0] * Math.cos(t) - Y[0] * Math.sin(t), X[1] * Math.cos(t) - Y[1] * Math.sin(t), X[2] * Math.cos(t) - Y[2] * Math.sin(t)];
  const rumbo = ((Math.atan2(adelante[0], adelante[1]) / r) % 360 + 360) % 360;
  const altura = Math.asin(Math.max(-1, Math.min(1, adelante[2]))) / r;
  const derecha0: V = [Math.cos(rumbo * r), -Math.sin(rumbo * r), 0];
  const arriba0 = cruz(derecha0, adelante);
  const giro = Math.atan2(punto(derecha, arriba0), punto(derecha, derecha0)) / r;
  const redondo = (v: number) => Math.round(v) + 0;  // «+ 0» quita el −0
  return { rumbo: redondo(rumbo) % 360, altura: redondo(altura), giro: redondo(giro) };
}

const RUMBOS = ["norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste"];
export const direccion = (az: number) => RUMBOS[Math.floor((((az % 360) + 360) % 360 + 22.5) / 45) % 8];

export interface Lectura {
  rumbo: number | null; altura: number | null; giro: number | null;
  lat: number | null; lon: number | null; precision: number | null;
}
export interface Sensores extends Lectura { activos: boolean; error: string | null; activar: () => Promise<void> }

type EventoBrujula = DeviceOrientationEvent & { webkitCompassHeading?: number };
type PermisoIOS = { requestPermission?: () => Promise<"granted" | "denied"> };

/** Enciende la brújula, el giroscopio y el GPS al tocar un botón (iOS exige un toque para pedir permiso). */
export function useSensores(): Sensores {
  const [lectura, setLectura] = useState<Lectura>({ rumbo: null, altura: null, giro: null, lat: null, lon: null, precision: null });
  const [activos, setActivos] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const limpiar = useRef<() => void>(() => {});

  const activar = useCallback(async () => {
    if (activos) return;
    if (!window.isSecureContext) {
      setError("El navegador solo da la brújula y el GPS en una conexión segura (https).");
      return;
    }
    setActivos(true); setError(null);
    const permiso = (window.DeviceOrientationEvent as unknown as PermisoIOS | undefined)?.requestPermission;
    if (permiso) {
      try { if ((await permiso()) !== "granted") setError("Sin permiso para la brújula: se usará solo el GPS."); }
      catch { setError("No se pudo pedir permiso para la brújula."); }
    }
    let absoluta = false;
    const alGirar = (e: EventoBrujula, esAbsoluta: boolean) => {
      if (e.beta == null || e.gamma == null) return;
      let alfa: number | null = null;
      if (typeof e.webkitCompassHeading === "number") alfa = 360 - e.webkitCompassHeading;  // iOS: rumbo contra el norte
      else if (esAbsoluta || e.absolute) alfa = e.alpha;                                      // Android: alfa contra el norte
      if (alfa == null) return;
      const pantalla = window.screen?.orientation?.angle ?? 0;
      setLectura((l) => ({ ...l, ...orientacionCamara(alfa as number, e.beta as number, e.gamma as number, pantalla) }));
    };
    const abs = (e: Event) => { absoluta = true; alGirar(e as EventoBrujula, true); };
    const rel = (e: Event) => { if (!absoluta) alGirar(e as EventoBrujula, false); };
    window.addEventListener("deviceorientationabsolute", abs);
    window.addEventListener("deviceorientation", rel);
    let vigia: number | null = null;
    if ("geolocation" in navigator) {
      vigia = navigator.geolocation.watchPosition(
        (p) => setLectura((l) => ({ ...l, lat: p.coords.latitude, lon: p.coords.longitude, precision: Math.round(p.coords.accuracy) })),
        () => setError((e) => e ?? "Sin permiso para la ubicación: elige la ciudad de la lista."),
        { enableHighAccuracy: true, maximumAge: 30000, timeout: 15000 });
    }
    limpiar.current = () => {
      window.removeEventListener("deviceorientationabsolute", abs);
      window.removeEventListener("deviceorientation", rel);
      if (vigia != null) navigator.geolocation.clearWatch(vigia);
    };
  }, [activos]);

  useEffect(() => () => limpiar.current(), []);
  return { ...lectura, activos, error, activar };
}
