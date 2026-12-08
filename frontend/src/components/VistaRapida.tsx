import { Link } from "react-router-dom";
import type { Detalle } from "../api";
import { useApi } from "../hooks";
import { LeyendaCielo, useImagenCielo } from "./EstadoLocal";
import { Modal } from "./Modal";
import { Materia } from "./ui";

/** Vista rápida de un candidato (desde el panel o el mapa) con una imagen real del cielo alrededor. */
export function VistaRapida({ id, cerrar }: { id: number | null; cerrar: () => void }) {
  const { datos: d, error } = useApi<Detalle>(id ? `/candidatos/${id}` : null);
  // Se pide como blob para leer X-Fuente: sin conexión con SkyView llega el recorte guardado del telescopio.
  const cielo = useImagenCielo(d ? d.ra : null, d ? d.dec : null);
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
            <figure>
              {cielo.img ? <img src={cielo.img.url} alt={cielo.img.fuente === "recorte" ? "Recorte de ciencia guardado del telescopio" : "Cielo real alrededor del objeto (DSS2)"} />
                : <p className="pista">{cielo.error ? "Imagen del cielo no disponible ahora (la fuente no respondió)." : "Cargando el cielo…"}</p>}
              <figcaption className="pista"><LeyendaCielo fuente={cielo.img?.fuente} enlinea="Cielo alrededor (6′, DSS2 vía SkyView)" /></figcaption>
            </figure>
          </div>
          <p className="pista">{d.p_real_frase} · {d.anomalia == null || d.anomalia < 0 ? d.anomalia_frase.toLowerCase() : `curva ${d.anomalia_frase.toLowerCase()}`} · {d.observaciones} observaciones · prioridad {d.prioridad_frase.toLowerCase()}</p>
        </>
      )}
    </Modal>
  );
}
