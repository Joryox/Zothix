import { useEffect, useState } from "react";
import { obtener } from "./api";

export function useApi<T>(ruta: string | null) {
  const [datos, setDatos] = useState<T | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    if (!ruta) return;
    let vivo = true;
    setDatos(null); setError(false);
    obtener<T>(ruta).then((d) => vivo && setDatos(d)).catch(() => vivo && setError(true));
    return () => { vivo = false; };
  }, [ruta]);
  return { datos, error };
}
