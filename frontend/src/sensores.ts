import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Sensores del celular para «Mira tu cielo»: brújula + giroscopio (orientación) y GPS (ubicación).
 *
 * El navegador da la orientación con tres ángulos (W3C DeviceOrientation):
 *   alfa  = giro alrededor del eje vertical (brújula),
 *   beta  = inclinación hacia adelante/atrás,
 *   gama  = inclinación hacia los lados.
 * Con ellos se arma la matriz de rotación R = Rz(alfa) · Rx(beta) · Ry(gama), que pasa del marco del celular
 * al de la Tierra (x = este, y = norte, z = arriba). La cámara de atrás mira hacia (0, 0, −1) en el marco del
 * celular; multiplicada por R da hacia dónde mira en el mundo: su parte este/norte da el rumbo y su parte
 * vertical, la altura sobre el horizonte.
 */
export function rumboCamara(alpha: number, beta: number, gamma: number): { rumbo: number; altura: number } {
  const r = Math.PI / 180;
  const [cA, sA, cB, sB, cG, sG] = [Math.cos(alpha * r), Math.sin(alpha * r), Math.cos(beta * r), Math.sin(beta * r), Math.cos(gamma * r), Math.sin(gamma * r)];
  // −(tercera columna de R): la dirección de la cámara de atrás en el marco de la Tierra.
  const este = -(cA * sG + sA * sB * cG);
  const norte = -(sA * sG - cA * sB * cG);
  const arriba = -(cB * cG);
  const rumbo = ((Math.atan2(este, norte) / r) % 360 + 360) % 360;  // 0° = norte, 90° = este
  const altura = Math.asin(Math.max(-1, Math.min(1, arriba))) / r;  // 0° = horizonte, 90° = cenit
  return { rumbo: (Math.round(rumbo) % 360) + 0, altura: Math.round(altura) + 0 };  // «+ 0» quita el −0
}

const RUMBOS = ["norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste"];
export const direccion = (az: number) => RUMBOS[Math.floor(((az % 360) + 22.5) / 45) % 8];

export interface Lectura {
  rumbo: number | null; altura: number | null;
  lat: number | null; lon: number | null; precision: number | null;
}
export interface Sensores extends Lectura { activos: boolean; error: string | null; activar: () => Promise<void> }

type EventoBrujula = DeviceOrientationEvent & { webkitCompassHeading?: number };
type PermisoIOS = { requestPermission?: () => Promise<"granted" | "denied"> };

/** Enciende la brújula, el giroscopio y el GPS al tocar el botón de cámara (iOS exige un toque para pedir permiso). */
export function useSensores(): Sensores {
  const [lectura, setLectura] = useState<Lectura>({ rumbo: null, altura: null, lat: null, lon: null, precision: null });
  const [activos, setActivos] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const limpiar = useRef<() => void>(() => {});

  const activar = useCallback(async () => {
    if (activos) return;
    if (!window.isSecureContext) {
      setError("El navegador solo da la brújula y el GPS en una conexión segura (https). Abre SothiX con «make web-celular».");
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
      if (typeof e.webkitCompassHeading === "number") alfa = 360 - e.webkitCompassHeading;  // iOS: rumbo ya medido contra el norte
      else if (esAbsoluta || e.absolute) alfa = e.alpha;                                      // Android: alfa medido contra el norte
      if (alfa == null) return;
      const { rumbo, altura } = rumboCamara(alfa, e.beta, e.gamma);
      setLectura((l) => ({ ...l, rumbo, altura }));
    };
    const abs = (e: Event) => { absoluta = true; alGirar(e as EventoBrujula, true); };
    const rel = (e: Event) => { if (!absoluta) alGirar(e as EventoBrujula, false); };
    window.addEventListener("deviceorientationabsolute", abs);
    window.addEventListener("deviceorientation", rel);
    let vigia: number | null = null;
    if ("geolocation" in navigator) {
      vigia = navigator.geolocation.watchPosition(
        (p) => setLectura((l) => ({ ...l, lat: p.coords.latitude, lon: p.coords.longitude, precision: Math.round(p.coords.accuracy) })),
        () => setError((e) => e ?? "Sin permiso para la ubicación: elige el lugar de la lista."),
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
