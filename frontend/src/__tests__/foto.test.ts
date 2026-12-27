import { describe, expect, it } from "vitest";
import { marcarDerecha, prepararFoto, segmentoExif } from "../foto";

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

  it("si_el_navegador_no_puede_abrirla_manda_la_original", async () => {
    const f = new File([new Uint8Array([1, 2, 3])], "rara.jpg", { type: "image/jpeg" });
    const lista = await prepararFoto(f);
    expect(lista.name).toBe("rara.jpg");
    expect(lista.size).toBe(3);
  });
});
