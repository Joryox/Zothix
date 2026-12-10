import { useEffect, useState } from "react";
import { Modal } from "./Modal";

const PASOS = [
  { t: "Toma una foto del cielo", d: "En «Mira tu cielo» toma o sube una foto (de día o de noche), o prueba un ejemplo." },
  { t: "SothiX te responde", d: "Te dice qué hay arriba y qué tan oscuro está tu cielo. Todo se calcula en esta computadora, sin internet, y la foto nunca se guarda." },
  { t: "¿Quieres ver más?", d: "«Supernovas» ordena alertas reales de telescopios con IA y «Pregúntale» responde con sus datos. Cómo funciona, el explorador y el centro en vivo están en «Más»." },
];
const CLAVE = "sothix-bienvenida-vista";

export function Bienvenida({ abierta, cerrar }: { abierta: boolean; cerrar: () => void }) {
  const [i, setI] = useState(0);
  useEffect(() => { if (abierta) setI(0); }, [abierta]);
  const terminar = () => { try { localStorage.setItem(CLAVE, "1"); } catch { /* sin almacenamiento */ } cerrar(); };
  return (
    <Modal abierto={abierta} cerrar={terminar} titulo={PASOS[i].t}
      pie={<>
        <button className="btn" onClick={terminar}>Saltar</button>
        {i > 0 && <button className="btn" onClick={() => setI(i - 1)}>Atrás</button>}
        {i < PASOS.length - 1 ? <button className="btn primary" onClick={() => setI(i + 1)}>Siguiente</button>
          : <button className="btn primary" onClick={terminar}>Empezar</button>}
      </>}>
      <p className="pista">Bienvenida · {i + 1} de {PASOS.length}</p>
      <p>{PASOS[i].d}</p>
      <div className="pasos-dots" aria-hidden="true">{PASOS.map((_, k) => <i key={k} className={k <= i ? "on" : ""} />)}</div>
    </Modal>
  );
}

export function yaVista(): boolean {
  try { return localStorage.getItem(CLAVE) === "1"; } catch { return true; }
}
