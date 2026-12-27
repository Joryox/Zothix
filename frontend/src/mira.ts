import { aAltAz, aLocal, cruz, deAltAz, deRaDec, punto, RAD, separacion, type Catalogo, type CieloAhora, type Cuerpo, type V3 } from "./cielo";
import { angulos, direccion, proyectar, type Marco } from "./sensores";

/**
 * Las cuentas de «Apuntar»: a qué se le pone nombre, dónde cae en la pantalla y qué se dice de lo que queda en el centro.
 * El navegador no reconoce nada: el servidor calculó dónde está cada cosa y aquí se acomoda sobre la imagen de la cámara.
 */
const CAMPO = 65;               // grados que abarca el lado largo del video en un celular común
export const EN_LA_MIRA = 8;    // grados: a esto o menos del centro, abajo sale qué es
export const SOL_CERCA = 25;    // grados: a esto o menos del centro, se avisa del Sol
const ESTRELLAS = 15;           // a cuántas estrellas se les pone nombre
const A_SIMPLE_VISTA = 2.5;     // magnitud: los planetas más débiles que esto no sirven de guía
const RADIO = { moon: 16, sun: 16, planeta: 10, estrella: 6 };   // píxeles del círculo que marca cada cosa
const BARRA = 56;               // píxeles de arriba donde van los botones: ahí no se escriben nombres
const ALTURA_DUDOSA = 10;       // grados: la altura sale de la gravedad y falla poco; si no coincide, no es esa luz

export interface Objeto { nombre: string; clase: "moon" | "sun" | "planeta" | "estrella"; v: V3; alt: number; az: number; magnitud: number; que: string }
/** Los grados que faltaron al rumbo y a la altura cuando se puso algo conocido en el centro. */
export interface Ajuste { rumbo: number; altura: number; con: string }
export interface Etiqueta { o: Objeto; x: number; y: number; radio: number; nombre: { x: number; ancla: "start" | "end" } | null }

export const conArticulo = (nombre: string) => (nombre === "Luna" ? "la Luna" : nombre);

/** La Luna, el Sol, los planetas y las 15 estrellas más brillantes que están arriba del horizonte, en orden de importancia. */
export function objetosDelCielo(cielo: CieloAhora, catalogo: Catalogo | null): Objeto[] {
  const cuerpo = (c: Cuerpo, clase: Objeto["clase"], que: string): Objeto =>
    ({ nombre: c.nombre, clase, v: deAltAz(c.alt, c.az), alt: c.alt, az: c.az, magnitud: c.magnitud ?? 0, que });
  const constelaciones = new Map(catalogo?.constelaciones.map((c) => [c.abreviatura, c.nombre]));
  const estrellas = (catalogo?.estrellas ?? []).flatMap((e): Objeto[] => {
    if (!e.nombre) return [];
    const v = aLocal(cielo.local_a_cielo, deRaDec(e.ra, e.dec));
    return [{ nombre: e.nombre, clase: "estrella", v, ...aAltAz(v), magnitud: e.magnitud, que: `Una estrella de la constelación ${constelaciones.get(e.constelacion) ?? e.constelacion}.` }];
  });
  const brillantes = (lista: Objeto[]) => lista.filter((o) => o.alt > 0).sort((a, b) => a.magnitud - b.magnitud);
  return [
    ...[cuerpo(cielo.luna, "moon", "El satélite de la Tierra."), cuerpo(cielo.sol, "sun", "Nuestra estrella.")].filter((o) => o.alt > 0),
    ...brillantes(cielo.planetas.map((p) => cuerpo(p, "planeta", p.como_verlo && p.como_verlo !== "a simple vista" ? `Un planeta. Solo se ve ${p.como_verlo}.` : "Un planeta."))),
    ...brillantes(estrellas).slice(0, ESTRELLAS),
  ];
}

const queTanAlto = (alt: number) => (alt < 15 ? "cerca del horizonte" : alt < 60 ? "a media altura" : "muy arriba");
/** Qué es, hacia dónde está y qué tan alto. De día, solo la Luna se alcanza a ver. */
export const describir = (o: Objeto, deDia: boolean) =>
  `${o.que} Está al ${direccion(o.az)}, ${queTanAlto(o.alt)}.` + (deDia && (o.clase === "planeta" || o.clase === "estrella") ? " Está ahí, pero de día no se ve." : "");

/** Distancia focal en píxeles de la pantalla. El video la llena y lo que sobra se recorta (object-fit: cover). */
export function focal(ancho: number, alto: number, videoAncho: number, videoAlto: number): number {
  const escala = Math.max(ancho / videoAncho, alto / videoAlto);
  return (escala * Math.max(videoAncho, videoAlto)) / 2 / Math.tan((CAMPO / 2) * RAD);
}

/** Lo que queda más cerca del centro, y a cuántos grados. */
export function masCercano(m: Marco, objetos: Objeto[]): { o: Objeto; lejos: number } | null {
  return objetos.reduce<{ o: Objeto; lejos: number } | null>((mejor, o) => {
    const lejos = separacion(m.adelante, o.v);
    return mejor && mejor.lejos <= lejos ? mejor : { o, lejos };
  }, null);
}

/** Hacia dónde mover el celular para encontrar algo: con palabras, y el ángulo de la flecha en la pantalla (0° derecha,
 *  90° abajo). Nunca guía hacia el Sol, y de día solo hacia la Luna, que es lo único que se ve. */
export function guiar(m: Marco, objetos: Objeto[], deDia: boolean): { o: Objeto; texto: string; flecha: number } | null {
  const faciles = objetos.filter((o) => o.clase === "moon" || (!deDia && o.clase === "planeta" && o.magnitud < A_SIMPLE_VISTA));
  const cerca = masCercano(m, faciles.length || deDia ? faciles : objetos.filter((o) => o.clase === "estrella"));
  if (!cerca) return null;
  const { o } = cerca, az = Math.atan2(m.adelante[0], m.adelante[1]);
  // Derecha y arriba según el horizonte, aunque el celular esté ladeado.
  const derecha: V3 = [Math.cos(az), -Math.sin(az), 0];
  const x = punto(o.v, derecha), y = punto(o.v, cruz(derecha, m.adelante)), z = punto(o.v, m.adelante);
  const texto = z < -0.5 ? "Date la vuelta" : z < 0 || Math.abs(x) >= Math.abs(y) ? `Gira a la ${x >= 0 ? "derecha" : "izquierda"}` : y > 0 ? "Sube el celular" : "Baja el celular";
  return { o, texto, flecha: Math.atan2(punto(o.v, m.abajo), punto(o.v, m.derecha)) / RAD };
}

/** Dónde va cada marca y cada nombre en la pantalla. Un nombre que chocaría con otro más importante no se escribe. */
export function acomodar(objetos: Objeto[], m: Marco, ancho: number, alto: number, f: number): Etiqueta[] {
  const puestos: [number, number, number, number][] = [[0, 0, ancho, BARRA]];
  return objetos.flatMap((o) => {
    const p = proyectar(m, o.v, ancho, alto, f);
    if (!p || p[0] < 0 || p[0] > ancho || p[1] < 0 || p[1] > alto) return [];
    const radio = RADIO[o.clase], aparte = radio === 16 ? 34 : 20;   // el de la Luna, afuera del círculo del centro
    const largo = 9 * o.nombre.length + aparte, cabe = p[0] + largo <= ancho, x0 = cabe ? p[0] : p[0] - largo;
    const caja: [number, number, number, number] = [x0, p[1] - 10, x0 + largo, p[1] + 10];
    const libre = !puestos.some((b) => caja[0] < b[2] && caja[2] > b[0] && caja[1] < b[3] && caja[3] > b[1]);
    if (libre) puestos.push(caja);
    return [{ o, x: p[0], y: p[1], radio, nombre: libre ? { x: cabe ? p[0] + aparte : p[0] - aparte, ancla: cabe ? "start" as const : "end" as const } : null }];
  });
}

/** Lo que podría ser la luz del centro: está a la altura a la que apunta el celular y se ve a simple vista. Primero la Luna,
 *  porque con la brújula muy perdida las demás cambian de lugar; luego, lo más cercano. */
export function paraAjustar(m: Marco, objetos: Objeto[], deDia: boolean): Objeto[] {
  const { altura } = angulos(m);
  return objetos
    .filter((o) => Math.abs(o.alt - altura) <= ALTURA_DUDOSA && (o.clase === "moon" || (!deDia && o.clase !== "sun" && o.magnitud < A_SIMPLE_VISTA)))
    .map((o) => ({ o, lejos: o.clase === "moon" ? -1 : separacion(m.adelante, o.v) }))
    .sort((a, b) => a.lejos - b.lejos).slice(0, 5).map(({ o }) => o);
}

/** Lo que hay que sumar al rumbo y a la altura para que ese objeto quede en el centro. */
export function ajustarCon(m: Marco, o: Objeto): Ajuste {
  const a = angulos(m);
  return { rumbo: ((o.az - a.rumbo + 540) % 360) - 180, altura: o.alt - a.altura, con: conArticulo(o.nombre) };
}
