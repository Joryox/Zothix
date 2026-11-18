import { useState } from "react";
import type { RetoItem } from "../api";
import { Modal } from "../components/Modal";
import { ComoLeer, Materia } from "../components/ui";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function Reto() {
  const [ronda, setRonda] = useState(1);
  const { datos, error } = useApi<RetoItem[]>(`/reto?n=10&semilla=${ronda}`);
  const [i, setI] = useState(0);
  const [resp, setResp] = useState<("real" | "falso")[]>([]);
  const [ayuda, setAyuda] = useState(() => !new URLSearchParams(window.location.search).has("captura"));
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  if (!datos) return <p className="muted">{T.cargando}</p>;
  const actual = datos[i];
  const respondida = resp.length > i;
  const fin = resp.length === datos.length;
  const tus = resp.filter((r, k) => r === datos[k].etiqueta).length;
  const red = datos.slice(0, resp.length).filter((d) => d.red_dice === d.etiqueta).length;
  const otra = () => { setRonda(ronda + 1); setI(0); setResp([]); };
  return (
    <>
      <div className="cabecera"><h1 style={{ margin: 0 }}>Reto: ¿humano o IA?</h1><Materia m="VCML" /></div>
      <p className="muted" style={{ maxWidth: 720 }}>Mira las tres fotos y decide si la detección es real o un defecto. Son casos que la red neuronal nunca vio al entrenar (conjunto de prueba). Al final se compara tu resultado con el suyo.</p>
      <button className="btn" onClick={() => setAyuda(true)} aria-haspopup="dialog">¿Cómo se juega?</button>
      <Modal abierto={ayuda} cerrar={() => setAyuda(false)} titulo="¿Cómo se juega?" pie={<button className="btn primary" onClick={() => setAyuda(false)}>Empezar</button>}>
        <ol>
          <li>Verás tres fotos de una detección real del telescopio ZTF: la foto nueva, la de referencia y «lo que cambió» (la resta).</li>
          <li>Decide si es <strong>real</strong> (un objeto astronómico) o <strong>falso</strong> (un defecto de la cámara, un rayo cósmico o similar).</li>
          <li>Después de cada respuesta verás la correcta y lo que dijo la red neuronal. Son diez casos.</li>
        </ol>
        <ComoLeer titulo="Pista">Un objeto real suele dejar un punto redondo y nítido en el centro de «Lo que cambió». Los falsos suelen ser rayas, píxeles sueltos o manchas sin forma.</ComoLeer>
        <p className="pista">Los casos salen del conjunto de prueba: la red nunca los vio al entrenar. La «respuesta correcta» es la etiqueta construida con reglas (ver documentación).</p>
      </Modal>
      {!fin ? (
        <section className="glass card">
          <p className="pista">Caso {i + 1} de {datos.length} · tú {tus} · red {red}</p>
          <div className="reto-img">
            {[["science", "Foto nueva"], ["template", "Foto de referencia"], ["difference", "Lo que cambió"]].map(([k, n]) => (
              <figure key={k} style={{ margin: 0 }}><img src={`/api/v1/objetos/${actual.oid}/recorte/${k}.png`} alt={n} /><figcaption className="pista">{n}</figcaption></figure>
            ))}
          </div>
          {!respondida ? (
            <div className="fila-botones" style={{ justifyContent: "center" }}>
              <button className="btn primary" onClick={() => setResp([...resp, "real"])}>Es real</button>
              <button className="btn" onClick={() => setResp([...resp, "falso"])}>Es falso</button>
            </div>
          ) : (
            <div style={{ marginTop: 14 }}>
              <p>Respuesta correcta: <strong>{actual.etiqueta}</strong>. Tú dijiste <strong className={resp[i] === actual.etiqueta ? "ok" : "mal"}>{resp[i]}</strong>; la red dijo <strong className={actual.red_dice === actual.etiqueta ? "ok" : "mal"}>{actual.red_dice}</strong> ({(actual.p_red * 100).toFixed(0)} % de que es real).</p>
              <div className="fila-botones"><button className="btn primary" onClick={() => setI(i + 1)}>{i + 1 < datos.length ? "Siguiente" : "Ver resultado"}</button></div>
            </div>
          )}
        </section>
      ) : (
        <section className="glass card" style={{ textAlign: "center" }}>
          <h2>Resultado</h2>
          <p style={{ fontSize: "1.4rem" }}>Tú: <strong>{tus} de {datos.length}</strong> · Red neuronal: <strong>{red} de {datos.length}</strong></p>
          <p className="muted">{tus > red ? "¡Le ganaste a la red esta vez!" : tus === red ? "Empate." : "La red ganó esta ronda."} La «respuesta correcta» es la etiqueta del conjunto de prueba, construida con reglas (ver documentación).</p>
          <button className="btn primary" onClick={otra}>Jugar otra ronda</button>
        </section>
      )}
    </>
  );
}
