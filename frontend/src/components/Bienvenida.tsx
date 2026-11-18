import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";

const PASOS = [
  { t: "¿Qué es una alerta?", d: "Los telescopios fotografían el cielo noche tras noche. Cuando algo cambia entre dos fotos —una estrella que brilla más, algo que aparece o se mueve— se genera una alerta. El observatorio Rubin ya emite millones por noche." },
  { t: "¿Qué hace SothiX?", d: "Revisa alertas reales del telescopio ZTF. Una red neuronal descarta los defectos de cámara, otros modelos leen cómo cambia el brillo y miden qué tan raro es, y un agente de inteligencia artificial decide qué conviene mirar primero y a qué hora observarlo desde México." },
  { t: "¿Cómo lo uso?", d: "Empieza por el panel: la lista ya está ordenada. Abre un candidato para ver la evidencia explicada. «Cómo piensa SothiX» muestra el recorrido completo de una alerta, el mapa ubica los candidatos en el cielo y el reto te deja competir con la red neuronal. Las palabras técnicas están en el glosario." },
];
const CLAVE = "sothix-bienvenida-vista";

export function Bienvenida({ abierta, cerrar }: { abierta: boolean; cerrar: () => void }) {
  const [i, setI] = useState(0);
  useEffect(() => { if (abierta) setI(0); }, [abierta]);
  const terminar = () => { try { localStorage.setItem(CLAVE, "1"); } catch { /* sin almacenamiento */ } cerrar(); };
  return (
    <AnimatePresence>
      {abierta && (
        <motion.div className="modal-fondo" role="dialog" aria-modal="true" aria-labelledby="t-bienvenida" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
          <motion.div className="glass modal" initial={{ y: 30, scale: 0.97 }} animate={{ y: 0, scale: 1 }} transition={{ duration: 0.35 }}>
            <p className="pista">Bienvenida · {i + 1} de {PASOS.length}</p>
            <h2 id="t-bienvenida">{PASOS[i].t}</h2>
            <p>{PASOS[i].d}</p>
            <div className="pasos-dots" aria-hidden="true">{PASOS.map((_, k) => <i key={k} className={k <= i ? "on" : ""} />)}</div>
            <div className="fila-botones">
              <button className="btn" onClick={terminar}>Saltar</button>
              {i > 0 && <button className="btn" onClick={() => setI(i - 1)}>Atrás</button>}
              {i < PASOS.length - 1 ? <button className="btn primary" onClick={() => setI(i + 1)}>Siguiente</button>
                : <button className="btn primary" onClick={terminar}>Empezar</button>}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function yaVista(): boolean {
  try { return localStorage.getItem(CLAVE) === "1"; } catch { return true; }
}
