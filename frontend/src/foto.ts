/**
 * Prepara la foto antes de mandarla. Un celular toma fotos de 3 a 15 MB, pero el servidor las analiza a 1 024 px de lado
 * largo: mandarlas completas solo gasta datos y tiempo. Aquí se reducen a LADO_ENVIO píxeles y se conservan sus datos
 * EXIF (fecha, lugar y lente). El navegador no analiza nada: eso lo hace el servidor.
 */
// Medido con 13 fotos: a 2 048 px salen las mismas constelaciones y la misma calificación del cielo que con la original;
// a 1 600 px, la calificación cambió en dos.
export const LADO_ENVIO = 2048;
const CALIDADES = [0.85, 0.7, 0.55];  // se baja solo si la foto tiene tanto detalle que aún pesa más que PESO_ENVIO
const PESO_ENVIO = 600_000;          // bytes: con mala señal («3G», unos 50 kB por segundo) sube en menos de 15 s
const ORIENTACION = 0x0112;          // etiqueta EXIF: cuánto hay que girar la foto para verla derecha
export const MAX_MB = 15;            // lo mismo que acepta el servidor (MAX_BYTES en routers/analisis.py)

/** El segmento EXIF de un JPEG (APP1), con su encabezado, o null si no trae. */
export function segmentoExif(jpeg: Uint8Array): Uint8Array | null {
  if (jpeg[0] !== 0xff || jpeg[1] !== 0xd8) return null;
  let i = 2;
  while (i + 4 <= jpeg.length && jpeg[i] === 0xff) {
    const marca = jpeg[i + 1];
    if (marca === 0xff) { i += 1; continue; }          // relleno entre segmentos
    if (marca === 0xda || marca === 0xd9) return null; // ya empezó la imagen: no hay EXIF
    const largo = (jpeg[i + 2] << 8) | jpeg[i + 3];
    if (marca === 0xe1 && String.fromCharCode(...jpeg.subarray(i + 4, i + 8)) === "Exif") return jpeg.slice(i, i + 2 + largo);
    i += 2 + largo;
  }
  return null;
}

/** Marca el EXIF como «ya está derecha». Al dibujar la foto el navegador la endereza: si se dejara la orientación
 *  original, el servidor la giraría otra vez. */
export function marcarDerecha(exif: Uint8Array): Uint8Array {
  const copia = exif.slice();
  const tiff = new DataView(copia.buffer, copia.byteOffset + 10);  // marca (2) + largo (2) + «Exif\0\0» (6)
  const menor = tiff.getUint16(0) === 0x4949;                      // «II»: los números van del byte menor al mayor
  const directorio = tiff.getUint32(4, menor);
  const entradas = tiff.getUint16(directorio, menor);
  for (let k = 0; k < entradas; k++) {
    const e = directorio + 2 + 12 * k;
    if (tiff.getUint16(e, menor) === ORIENTACION) tiff.setUint16(e + 8, 1, menor);
  }
  return copia;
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
    const exif = segmentoExif(bytes);
    const partes: BlobPart[] = exif ? [chica.slice(0, 2), marcarDerecha(exif), chica.slice(2)] : [chica];
    const lista = new File(partes, f.name, { type: "image/jpeg" });
    return lista.size < original.size ? lista : original;
  } catch {
    return original;
  }
}
