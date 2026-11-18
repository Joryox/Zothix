import { Link } from "react-router-dom";
import type { Detalle } from "../api";
import { useApi } from "../hooks";
import { Modal } from "./Modal";
import { Materia } from "./ui";

/** Vista rápida de un candidato (desde el panel o el mapa) con una imagen real del cielo alrededor. */
export function VistaRapida({ id, cerrar }: { id: number | null; cerrar: () => void }) {
  const { datos: d, error } = useApi<Detalle>(id ? `/candidatos/${id}` : null);
  return (
    <Modal abierto={id !== null} cerrar={cerrar} titulo={d ? d.oid : "Candidato"} ancho={720}
      pie={d && <Link className="btn primary" to={`/candidato/${d.id}`} onClick={cerrar} style={{ textDecoration: "none" }}>Abrir la ficha completa</Link>}>
      {error && <p className="aviso">No se pudo cargar el candidato.</p>}
      {!d && !error && <p className="muted">Cargando…</p>}
      {d && (
        <>
          <p>{d.survey && <span className="chip survey">{d.survey}</span>} <span className="chip" title={d.clase.que_es}>{d.clase.es}</span> {d.clase.que_es}</p>
          <p style={{ fontSize: "1.02rem" }}>{d.resumen}</p>
          <div className="vista-imgs">
            <figure><img src={`/api/v1/objetos/${d.oid}/recorte/difference.png`} alt={`Lo que cambió (imagen de diferencia de ${d.survey ?? "ZTF"})`} /><figcaption className="pista">Lo que cambió ({d.survey ?? "ZTF"}) <Materia m="VCML" /></figcaption></figure>
            <figure><img src={`/api/v1/objetos/${d.oid}/gradcam.png`} alt="Dónde miró la red neuronal" /><figcaption className="pista">Dónde miró la red</figcaption></figure>
            <figure><img src={`/api/v1/cielo/imagen?ra=${d.ra.toFixed(4)}&dec=${d.dec.toFixed(4)}&fov=0.1`} alt="Cielo real alrededor del objeto (DSS2)" loading="lazy" onError={(e) => { (e.target as HTMLImageElement).alt = "Imagen del cielo no disponible ahora (la fuente no respondió)."; }} /><figcaption className="pista">Cielo alrededor (6′, DSS2 vía SkyView)</figcaption></figure>
          </div>
          <p className="pista">{d.p_real_frase} · curva {d.anomalia_frase.toLowerCase()} · {d.observaciones} observaciones · prioridad {d.prioridad_frase.toLowerCase()}</p>
        </>
      )}
    </Modal>
  );
}
