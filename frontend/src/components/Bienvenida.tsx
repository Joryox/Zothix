import { useEffect, useState } from "react";
import { Modal } from "./Modal";

const PASOS = [
  { t: "Toma una foto del cielo", d: "Entra a «Mira tu cielo» y toma o sube una foto del cielo (de día o de noche). Si no tienes una, prueba con los ejemplos." },
  { t: "SothiX te responde", d: "Cuenta las estrellas de tu foto, mide qué tan claro está el fondo y te dice qué tan oscuro es tu cielo, qué constelaciones y objetos había arriba y por qué llegó a esa conclusión. Todo se calcula en esta computadora, sin internet, y la foto nunca se guarda." },
  { t: "¿Quieres ver más?", d: "«Supernovas» muestra alertas reales de los telescopios ZTF y Rubin ordenadas por un agente de inteligencia artificial, y «Pregúntale» responde preguntas con sus propios datos. Todo lo demás (cómo piensa, modelos, mapa, en vivo, reto, glosario) está en el menú «Más»." },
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
