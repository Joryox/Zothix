import { redondearLugar, type Lectura } from "./sensores";

/**
 * Prepara la foto antes de mandarla. Un celular toma fotos de 3 a 15 MB, pero el servidor las analiza a 1 024 px de lado
 * largo: mandarlas completas solo gasta datos y tiempo. Aquí se reducen a LADO_ENVIO píxeles y se conservan sus datos
 * EXIF (fecha, lente y lugar, que se redondea). El navegador no analiza nada: eso lo hace el servidor.
 */
// Medido con 13 fotos: a 2 048 px salen las mismas constelaciones y la misma calificación del cielo que con la original;
// a 1 600 px, la calificación cambió en dos.
export const LADO_ENVIO = 2048;
const CALIDADES = [0.85, 0.7, 0.55];  // se baja solo si la foto tiene tanto detalle que aún pesa más que PESO_ENVIO
const PESO_ENVIO = 600_000;          // bytes: con mala señal («3G», unos 50 kB por segundo) sube en menos de 15 s
const ORIENTACION = 0x0112;          // etiqueta EXIF: cuánto hay que girar la foto para verla derecha
const GPS = 0x8825;                  // etiqueta EXIF: dónde empieza el directorio del GPS
const LATITUD = 2, LONGITUD = 4;     // y sus etiquetas
export const MAX_MB = 15;            // lo mismo que acepta el servidor (MAX_BYTES en routers/analisis.py)

/** El segmento EXIF de un JPEG (APP1), con su encabezado, o null si no trae. Son los bytes de la foto, no una copia. */
export function segmentoExif(jpeg: Uint8Array): Uint8Array | null {
  if (jpeg[0] !== 0xff || jpeg[1] !== 0xd8) return null;
  let i = 2;
  while (i + 4 <= jpeg.length && jpeg[i] === 0xff) {
    const marca = jpeg[i + 1];
    if (marca === 0xff) { i += 1; continue; }          // relleno entre segmentos
    if (marca === 0xda || marca === 0xd9) return null; // ya empezó la imagen: no hay EXIF
    const largo = (jpeg[i + 2] << 8) | jpeg[i + 3];
    if (marca === 0xe1 && String.fromCharCode(...jpeg.subarray(i + 4, i + 8)) === "Exif") return jpeg.subarray(i, i + 2 + largo);
    i += 2 + largo;
  }
  return null;
}

/** El contenido de un segmento EXIF, si sus números van del byte menor al mayor («II»), y su directorio principal. */
function leerExif(exif: Uint8Array) {
  const tiff = new DataView(exif.buffer, exif.byteOffset + 10, exif.byteLength - 10);  // marca (2) + largo (2) + «Exif\0\0» (6)
  const menor = tiff.getUint16(0) === 0x4949;
  /** De cada etiqueta de un directorio, en qué byte está su valor. */
  const directorio = (inicio: number) => new Map(Array.from({ length: tiff.getUint16(inicio, menor) }, (_, k) => {
    const entrada = inicio + 2 + 12 * k;
    return [tiff.getUint16(entrada, menor), entrada + 8] as const;
  }));
  return { tiff, menor, directorio, principal: directorio(tiff.getUint32(4, menor)) };
}

/** Marca el EXIF como «ya está derecha». Al dibujar la foto el navegador la endereza: si se dejara la orientación
 *  original, el servidor la giraría otra vez. */
export function marcarDerecha(exif: Uint8Array): Uint8Array {
  const copia = exif.slice();
  const { tiff, menor, principal } = leerExif(copia);
  const valor = principal.get(ORIENTACION);
  if (valor != null) tiff.setUint16(valor, 1, menor);
  return copia;
}

/** Redondea a 0.1° (unos 11 km) la latitud y la longitud que la cámara guardó en la foto. Cambia los mismos bytes. */
export function redondearGps(exif: Uint8Array): void {
  try {
    const { tiff, menor, directorio, principal } = leerExif(exif);
    const inicio = principal.get(GPS);
    if (inicio == null) return;
    const gps = directorio(tiff.getUint32(inicio, menor));
    for (const valor of [gps.get(LATITUD), gps.get(LONGITUD)]) {
      if (valor == null) continue;
      const donde = tiff.getUint32(valor, menor);   // tres fracciones de 8 bytes: grados, minutos y segundos
      const parte = (k: number) => tiff.getUint32(donde + 8 * k, menor) / (tiff.getUint32(donde + 8 * k + 4, menor) || 1);
      const minutos = Math.round(redondearLugar(parte(0) + parte(1) / 60 + parte(2) / 3600) * 60);
      [Math.floor(minutos / 60), minutos % 60, 0].forEach((v, k) => { tiff.setUint32(donde + 8 * k, v, menor); tiff.setUint32(donde + 8 * k + 4, 1, menor); });
    }
  } catch { exif.fill(0, 4); }   // un EXIF dañado no se puede redondear: se borra
}

async function abrir(archivo: Blob): Promise<HTMLImageElement> {
  const url = URL.createObjectURL(archivo);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    return img;
  } finally { URL.revokeObjectURL(url); }
}

/** La foto lista para mandar, ya en la memoria: así se puede reintentar aunque el celular borre el archivo de la cámara.
 *  Si no es un JPEG, si ya es chica o si el navegador no puede abrirla, va la original. */
export async function prepararFoto(f: File, lado = LADO_ENVIO): Promise<File> {
  let original = f;
  try {
    const bytes = new Uint8Array(await f.arrayBuffer());
    const exif = segmentoExif(bytes);
    if (exif) redondearGps(exif);
    original = new File([bytes], f.name, { type: f.type });
    if (bytes[0] !== 0xff || bytes[1] !== 0xd8) return original;
    const img = await abrir(original);
    const escala = lado / Math.max(img.naturalWidth, img.naturalHeight);
    if (escala >= 1) return original;
    const lienzo = document.createElement("canvas");
    lienzo.width = Math.round(img.naturalWidth * escala);
    lienzo.height = Math.round(img.naturalHeight * escala);
    const ctx = lienzo.getContext("2d");
    if (!ctx) return original;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, 0, 0, lienzo.width, lienzo.height);
    let chica: Blob | null = null;
    for (const calidad of CALIDADES) {
      chica = await new Promise<Blob | null>((listo) => lienzo.toBlob(listo, "image/jpeg", calidad));
      if (!chica) return original;
      if (chica.size <= PESO_ENVIO) break;
    }
    if (!chica) return original;
    const partes: BlobPart[] = exif ? [chica.slice(0, 2), marcarDerecha(exif), chica.slice(2)] : [chica];
    const lista = new File(partes, f.name, { type: "image/jpeg" });
    return lista.size < original.size ? lista : original;
  } catch {
    return original;
  }
}

/** La foto recién tomada en «Apuntar», con lo que medía el celular en ese instante. Espera en la memoria mientras se abre
 *  «Analizar»: no se guarda en el celular. */
export interface FotoTomada { archivo: File; lectura: Lectura }
let tomada: FotoTomada | null = null;
export const dejarFoto = (f: FotoTomada) => { tomada = f; };
export const recogerFoto = () => { const f = tomada; tomada = null; return f; };
