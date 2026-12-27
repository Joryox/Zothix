import { describe, expect, it } from "vitest";
import { marcarDerecha, prepararFoto, redondearGps, segmentoExif } from "../foto";

// jsdom no trae Blob.arrayBuffer: sin él, prepararFoto no puede leer la foto.
Blob.prototype.arrayBuffer ??= function (this: Blob) {
  return new Promise((listo) => { const lector = new FileReader(); lector.onload = () => listo(lector.result as ArrayBuffer); lector.readAsArrayBuffer(this); });
};

/** Un JPEG mínimo con EXIF: solo la etiqueta de orientación, en el orden de bytes pedido. */
function jpegConExif(orientacion: number, menor: boolean): Uint8Array {
  const tiff = new DataView(new ArrayBuffer(26));
  tiff.setUint16(0, menor ? 0x4949 : 0x4d4d);
  tiff.setUint16(2, 42, menor); tiff.setUint32(4, 8, menor);
  tiff.setUint16(8, 1, menor);                                      // una entrada
  tiff.setUint16(10, 0x0112, menor); tiff.setUint16(12, 3, menor); tiff.setUint32(14, 1, menor); tiff.setUint16(18, orientacion, menor);
  const exif = [0xff, 0xe1, 0, 34, ...[..."Exif"].map((c) => c.charCodeAt(0)), 0, 0, ...new Uint8Array(tiff.buffer)];
  return new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0, 4, 1, 2, ...exif, 0xff, 0xda, 0, 2, 9, 9, 0xff, 0xd9]);
}

describe("foto", () => {
  it("el_exif_se_conserva_y_se_marca_derecho_para_que_no_gire_dos_veces", () => {
    for (const menor of [true, false]) {
      const exif = segmentoExif(jpegConExif(6, menor)) as Uint8Array;
      expect(exif.length).toBe(36);
      const orientacion = (e: Uint8Array) => new DataView(e.buffer, e.byteOffset).getUint16(28, menor);
      expect(orientacion(exif)).toBe(6);
      expect(orientacion(marcarDerecha(exif))).toBe(1);
      expect(orientacion(exif)).toBe(6);                            // no cambia el original
    }
    expect(segmentoExif(new Uint8Array([0xff, 0xd8, 0xff, 0xda, 0, 2]))).toBeNull();
    expect(segmentoExif(new Uint8Array([1, 2, 3, 4]))).toBeNull();
  });

  it("el_lugar_que_trae_la_foto_se_redondea_antes_de_mandarla", async () => {
    for (const menor of [true, false]) {
      // El directorio principal (byte 8) apunta al del GPS (26), que dice dónde están la latitud (56) y la longitud (80).
      const tiff = new DataView(new ArrayBuffer(104));
      const entrada = (donde: number, etiqueta: number, tipo: number, cuantos: number, valor: number) => {
        tiff.setUint16(donde, etiqueta, menor); tiff.setUint16(donde + 2, tipo, menor); tiff.setUint32(donde + 4, cuantos, menor); tiff.setUint32(donde + 8, valor, menor);
      };
      tiff.setUint16(0, menor ? 0x4949 : 0x4d4d); tiff.setUint16(2, 42, menor); tiff.setUint32(4, 8, menor);
      tiff.setUint16(8, 1, menor); entrada(10, 0x8825, 4, 1, 26);
      tiff.setUint16(26, 2, menor); entrada(28, 2, 5, 3, 56); entrada(40, 4, 5, 3, 80);
      [19, 1, 21, 1, 2412, 100, 99, 1, 57, 1, 5, 1].forEach((v, k) => tiff.setUint32(56 + 4 * k, v, menor));   // 19° 21′ 24.12″ y 99° 57′ 5″
      const cuerpo = [0x45, 0x78, 0x69, 0x66, 0, 0, ...new Uint8Array(tiff.buffer)];
      const jpeg = new Uint8Array([0xff, 0xd8, 0xff, 0xe1, 0, cuerpo.length + 2, ...cuerpo, 0xff, 0xd9]);
      const enviada = segmentoExif(new Uint8Array(await (await prepararFoto(new File([jpeg], "x.jpg", { type: "image/jpeg" }))).arrayBuffer())) as Uint8Array;
      const lee = (k: number) => new DataView(enviada.buffer, enviada.byteOffset + 10).getUint32(56 + 4 * k, menor);
      expect([0, 1, 2, 3, 4, 5].map(lee)).toEqual([19, 1, 24, 1, 0, 1]);       // 19° 24′ = 19.4°
      expect([6, 7, 8, 9, 10, 11].map(lee)).toEqual([100, 1, 0, 1, 0, 1]);     // 99.95° sube a 100°
    }
    const roto = new Uint8Array([0xff, 0xe1, 0, 20, 0x45, 0x78, 0x69, 0x66, 0, 0, 0x49, 0x49, 42, 0, 200, 0, 0, 0]);
    redondearGps(roto);
    expect([...roto.subarray(4, 8)]).toEqual([0, 0, 0, 0]);                      // no se entiende: se borra
  });

  it("si_el_navegador_no_puede_abrirla_manda_la_original", async () => {
    const f = new File([new Uint8Array([1, 2, 3])], "rara.jpg", { type: "image/jpeg" });
    const lista = await prepararFoto(f);
    expect(lista.name).toBe("rara.jpg");
    expect(lista.size).toBe(3);
  });
});
