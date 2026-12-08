import { useEffect, useState } from "react";

/** Lo que responde GET /api/v1/salud/detalle (solo lo que usa la interfaz). */
export interface SaludDetalle {
  modo: "en línea" | "datos locales";
  ultima_ingesta: string | null;
  mensaje?: string;
  fuentes?: Record<string, boolean | null>;
}

const fecha = (iso: string) => new Date(iso).toLocaleString("es-MX", { dateStyle: "medium", timeStyle: "short" });

/** Aviso discreto: SothiX sigue funcionando sin fuentes externas, con lo guardado en Oracle.
 *  En línea no dibuja nada. Si la ruta aún no existe (404) o la API no responde, también calla:
 *  de la API caída ya avisa cada página. Se vuelve a consultar cada minuto. */
export function EstadoLocal() {
  const [d, setD] = useState<SaludDetalle | null>(null);
  useEffect(() => {
    let vivo = true;
    const leer = () => fetch("/api/v1/salud/detalle", { credentials: "same-origin" })
      .then((r) => (r.ok ? (r.json() as Promise<SaludDetalle>) : null))
      .then((v) => { if (vivo) setD(v); })
      .catch(() => { if (vivo) setD(null); });
    leer();
    const t = setInterval(leer, 60000);
    return () => { vivo = false; clearInterval(t); };
  }, []);
  if (!d || d.modo !== "datos locales") return null;
  return (
    <p className="aviso estado-local" role="status" title={d.mensaje}>
      <span aria-hidden="true">⛁ </span>Funcionando con datos locales · última ingesta {d.ultima_ingesta ? fecha(d.ultima_ingesta) : "desconocida"}
    </p>
  );
}

/** De dónde salió la imagen del cielo (cabecera X-Fuente de /api/v1/cielo/imagen). */
export type FuenteCielo = "cache" | "skyview" | "recorte";

/** Pide la imagen del cielo como blob para poder leer la cabecera X-Fuente (un <img> no puede leer cabeceras).
 *  Devuelve la URL local del blob (se libera al cambiar de objeto) y la fuente. */
export function useImagenCielo(ra: number | null, dec: number | null) {
  const [img, setImg] = useState<{ url: string; fuente: FuenteCielo | null } | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    if (ra === null || dec === null) return;
    let vivo = true;
    let url: string | null = null;
    setImg(null); setError(false);
    fetch(`/api/v1/cielo/imagen?ra=${ra.toFixed(4)}&dec=${dec.toFixed(4)}&fov=0.1`)
      .then(async (r) => {
        if (!r.ok) throw new Error(String(r.status));
        const fuente = (r.headers.get("X-Fuente") as FuenteCielo | null) ?? null;
        const blob = await r.blob();
        if (!vivo) return;
        url = URL.createObjectURL(blob);
        setImg({ url, fuente });
      })
      .catch(() => { if (vivo) setError(true); });
    return () => { vivo = false; if (url) URL.revokeObjectURL(url); };
  }, [ra, dec]);
  return { img, error };
}

/** Pie de foto honesto: dice si es el cielo de SkyView o el recorte guardado del telescopio. */
export function LeyendaCielo({ fuente, enlinea }: { fuente: FuenteCielo | null | undefined; enlinea: string }) {
  return fuente === "recorte"
    ? <>Recorte del telescopio (sin conexión con SkyView)</>
    : <>{enlinea}</>;
}
