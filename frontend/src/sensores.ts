import { useCallback, useEffect, useRef, useState } from "react";
import { cruz, punto, RAD, unitario, type V3 } from "./cielo";

/**
 * Sensores del celular: brújula y giroscopio (orientación) y GPS (ubicación).
 *
 * El navegador da la orientación con tres ángulos (W3C DeviceOrientation): alfa (giro alrededor del eje vertical,
 * la brújula), beta (inclinación hacia adelante o atrás) y gama (inclinación hacia los lados). Con ellos se arma la
 * matriz de rotación R = Rz(alfa) · Rx(beta) · Ry(gama), que pasa del marco del celular al de la Tierra
 * (x = este, y = norte, z = arriba). La cámara de atrás mira hacia (0, 0, −1) en el marco del celular: R por ese
 * vector dice hacia dónde mira en el mundo.
 */

/** Los ejes de la foto (hacia su derecha, hacia abajo y hacia donde mira la cámara) vistos en (este, norte, arriba). */
export interface Marco { derecha: V3; abajo: V3; adelante: V3 }
const marco = (derecha: V3, adelante: V3): Marco => ({ derecha, abajo: cruz(adelante, derecha), adelante });

export function marcoCamara(alpha: number, beta: number, gamma: number, pantalla = 0): Marco {
  const [cA, sA, cB, sB, cG, sG] = [Math.cos(alpha * RAD), Math.sin(alpha * RAD), Math.cos(beta * RAD), Math.sin(beta * RAD), Math.cos(gamma * RAD), Math.sin(gamma * RAD)];
  // Columnas de R = Rz(α)·Rx(β)·Ry(γ): los ejes x, y, z del celular vistos en (este, norte, arriba).
  const X: V3 = [cA * cG - sA * sB * sG, sA * cG + cA * sB * sG, -cB * sG];
  const Y: V3 = [-sA * cB, cA * cB, sB];
  const Z: V3 = [cA * sG + sA * sB * cG, sA * sG - cA * sB * cG, cB * cG];
  // Si la pantalla está girada (horizontal), «derecha de la foto» es otro eje del celular: con la pantalla girada 90° a
  // la izquierda (ángulo 90), la derecha de la foto es el −y del celular.
  const [c, s] = [Math.cos(pantalla * RAD), Math.sin(pantalla * RAD)];
  return marco([X[0] * c - Y[0] * s, X[1] * c - Y[1] * s, X[2] * c - Y[2] * s], [-Z[0], -Z[1], -Z[2]]);
}

/** El rumbo (azimut), la altura sobre el horizonte y el giro (cuánto está ladeada la foto): los mismos tres ángulos que
 *  usa el servidor (ejes_locales, en camara.py). */
export function angulos({ derecha, adelante }: Marco): { rumbo: number; altura: number; giro: number } {
  const az = Math.atan2(adelante[0], adelante[1]);
  const derecha0: V3 = [Math.cos(az), -Math.sin(az), 0];
  const decimales = (v: number) => Math.round(v * 100) / 100 + 0;  // «+ 0» quita el −0
  return {
    rumbo: decimales((az / RAD + 360) % 360) % 360,
    altura: decimales(Math.asin(Math.max(-1, Math.min(1, adelante[2]))) / RAD),
    giro: decimales(Math.atan2(punto(derecha, cruz(derecha0, adelante)), punto(derecha, derecha0)) / RAD),
  };
}

/** Mezcla la lectura nueva con la anterior para que nada tiemble (`peso` de 0 a 1). Se mezclan las direcciones y no los
 *  ángulos: así no hay un brinco al pasar de 359° a 0°. */
export function suavizar(antes: Marco | null, nuevo: Marco, peso: number): Marco {
  if (!antes || punto(antes.adelante, nuevo.adelante) < 0) return nuevo;   // la primera, o se volteó de golpe
  const mezcla = (a: V3, b: V3): V3 => [a[0] + peso * (b[0] - a[0]), a[1] + peso * (b[1] - a[1]), a[2] + peso * (b[2] - a[2])];
  const adelante = unitario(mezcla(antes.adelante, nuevo.adelante));
  const d = mezcla(antes.derecha, nuevo.derecha), k = punto(d, adelante);   // la derecha debe quedar perpendicular
  return marco(unitario([d[0] - k * adelante[0], d[1] - k * adelante[1], d[2] - k * adelante[2]]), adelante);
}

/** Gira hacia el este los grados que falla la brújula y sube los que falla la altura, sin ladear el horizonte. Es la misma
 *  cuenta con la que el servidor corrige la brújula con la Luna (corregir, en cuerpos.py). */
export function corregir(m: Marco, rumbo: number, altura = 0): Marco {
  const [c, s, ca, sa] = [Math.cos(rumbo * RAD), Math.sin(rumbo * RAD), Math.cos(altura * RAD), Math.sin(altura * RAD)];
  const girar = ([e, n, u]: V3): V3 => [e * c + n * s, n * c - e * s, u];
  const adelante = girar(m.adelante);
  const az = Math.atan2(adelante[0], adelante[1]), eje: V3 = [Math.cos(az), -Math.sin(az), 0];
  const subir = (v: V3): V3 => {   // fórmula de Rodrigues alrededor de un eje horizontal
    const w = cruz(eje, v), k = punto(eje, v) * (1 - ca);
    return [v[0] * ca + w[0] * sa + eje[0] * k, v[1] * ca + w[1] * sa + eje[1] * k, v[2] * ca + w[2] * sa + eje[2] * k];
  };
  return marco(subir(girar(m.derecha)), subir(adelante));
}

/** Dónde cae una dirección en una imagen de `ancho` × `alto`, con el mismo modelo de cámara que usa el servidor en el
 *  paso 5 (camara.py). `f` es la distancia focal en píxeles. Si queda atrás de la cámara, null. */
export function proyectar(m: Marco, v: V3, ancho: number, alto: number, f: number): [number, number] | null {
  const z = punto(v, m.adelante);
  return z < 0.05 ? null : [ancho / 2 + (f * punto(v, m.derecha)) / z, alto / 2 + (f * punto(v, m.abajo)) / z];
}

const RUMBOS = ["norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste"];
export const direccion = (az: number) => RUMBOS[Math.floor((((az % 360) + 360) % 360 + 22.5) / 45) % 8];

/** Lo que medía el celular al tomar la foto. El lugar va redondeado a 0.1° (unos 11 km): el exacto nunca sale de aquí. */
export interface Lectura { rumbo: number | null; altura: number | null; giro: number | null; lat: number | null; lon: number | null; momento: string }
export interface Sensores { marco: Marco | null; lat: number | null; lon: number | null; activos: boolean; error: string | null; activar: () => Promise<void> }
export const redondearLugar = (grados: number) => Math.round(grados * 10) / 10;

type EventoBrujula = DeviceOrientationEvent & { webkitCompassHeading?: number };
type ConPermiso = { requestPermission?: (absoluta?: boolean) => Promise<"granted" | "denied"> };
const CALMA = 120;         // milisegundos que tarda la imagen en alcanzar al celular: más es más suave, pero va atrás
const LEVANTADO = 80;      // grados: con el celular más levantado que esto, el rumbo del iPhone deja de servir

/** Enciende la brújula, el giroscopio y el GPS al tocar un botón (el iPhone exige un toque para pedir permiso). */
export function useSensores(): Sensores {
  const [estado, setEstado] = useState<Pick<Sensores, "marco" | "lat" | "lon">>({ marco: null, lat: null, lon: null });
  const [activos, setActivos] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const limpiar = useRef<() => void>(() => {});

  const activar = useCallback(async () => {
    if (activos) return;
    if (!window.isSecureContext) {
      setError("El navegador solo da la brújula y el GPS en una conexión segura (https).");
      return;
    }
    // El permiso se pide aquí mismo, en el toque y antes de cualquier espera. Sin el «true» no incluye la brújula.
    const permiso = (window.DeviceOrientationEvent as unknown as ConPermiso | undefined)?.requestPermission?.(true);
    setActivos(true); setError(null);
    let apagado = false;
    limpiar.current = () => { apagado = true; };
    try { if (permiso && (await permiso) !== "granted") setError("Sin permiso para la brújula."); }
    catch { setError("No se pudo pedir permiso para la brújula."); }
    if (apagado) return;   // se salió de la pantalla antes de contestar

    let absoluta = false, ultimo: Marco | null = null, cuando = 0, cuadro = 0, diferencia: V3 | null = null;
    const alGirar = (e: EventoBrujula, esAbsoluta: boolean) => {
      if (e.beta == null || e.gamma == null) return;
      let alfa: number | null = null;
      if (typeof e.webkitCompassHeading === "number") {
        // iPhone: el rumbo es el de la orilla de arriba del celular y no sirve al levantarlo más allá de la vertical;
        // `alpha` sí sirve siempre, pero empieza a contar desde donde sea. Mientras el celular está inclinado hacia ti se
        // mide la diferencia entre los dos, y con ella `alpha` queda contra el norte.
        if (e.alpha != null && Math.abs(e.beta) < LEVANTADO && Math.abs(e.gamma) < 45) {
          const d = (-e.webkitCompassHeading - e.alpha) * RAD, nueva: V3 = [Math.cos(d), Math.sin(d), 0];
          diferencia = diferencia ? unitario([diferencia[0] * 0.9 + nueva[0] * 0.1, diferencia[1] * 0.9 + nueva[1] * 0.1, 0]) : nueva;
        }
        alfa = diferencia && e.alpha != null ? e.alpha + Math.atan2(diferencia[1], diferencia[0]) / RAD : -e.webkitCompassHeading;
      } else if (esAbsoluta || e.absolute) alfa = e.alpha;                                    // Android: alfa contra el norte
      if (alfa == null) return;
      const peso = 1 - Math.exp(-Math.max(16, e.timeStamp - cuando) / CALMA);
      cuando = e.timeStamp;
      ultimo = suavizar(ultimo, marcoCamara(alfa, e.beta, e.gamma, window.screen?.orientation?.angle ?? 0), peso);
      cuadro ||= requestAnimationFrame(() => { cuadro = 0; setEstado((l) => ({ ...l, marco: ultimo })); });  // una vez por cuadro
    };
    const abs = (e: Event) => { absoluta = true; alGirar(e as EventoBrujula, true); };
    const rel = (e: Event) => { if (!absoluta) alGirar(e as EventoBrujula, false); };
    window.addEventListener("deviceorientationabsolute", abs);
    window.addEventListener("deviceorientation", rel);
    let vigia: number | null = null;
    const sinLugar = () => setError((e) => e ?? "Sin tu ubicación no sé qué cielo te toca: elige tu ciudad.");
    if (!("geolocation" in navigator)) sinLugar();
    else {
      vigia = navigator.geolocation.watchPosition(
        (p) => setEstado((l) => ({ ...l, lat: redondearLugar(p.coords.latitude), lon: redondearLugar(p.coords.longitude) })),
        sinLugar, { maximumAge: 600000, timeout: 15000 });
    }
    limpiar.current = () => {
      window.removeEventListener("deviceorientationabsolute", abs);
      window.removeEventListener("deviceorientation", rel);
      cancelAnimationFrame(cuadro);
      if (vigia != null) navigator.geolocation.clearWatch(vigia);
    };
  }, [activos]);

  useEffect(() => () => limpiar.current(), []);
  return { ...estado, activos, error, activar };
}
