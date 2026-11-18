import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";

const PASOS = [
  { ruta: "/", t: "1 · El problema", d: "Rubin emite cientos de miles de alertas por noche; nadie puede revisarlas. SothiX ordena las que merecen una mirada. Los números del panel son reales.", min: 0.5 },
  { ruta: "/como-piensa", t: "2 · Dónde está cada materia", d: "Recorre los siete pasos: 1–4 son Visión y ML (red neuronal, Grad-CAM, curvas, rarezas); 5–7 son IA (reglas, Bayes, lógica difusa, búsqueda).", min: 1 },
  { ruta: "/explorador", t: "3 · El cielo real", d: "«Volar hasta» el primer candidato y «El cielo de esta noche» desde Cananea: horizonte, Luna y observables ahora.", min: 1 },
  { ruta: "/vivo", t: "4 · El sistema trabajando", d: "Pulsa «Ingerir más ahora»: peticiones reales a ALeRCE, esperas, inferencias y el objeto nuevo en la bitácora.", min: 0.75 },
  { ruta: "/preguntale", t: "5 · Pregúntale a SothiX", d: "«¿Qué miro esta noche desde Cananea?» y «¿Dónde está la IA?». Abre «Ver por qué respondió así».", min: 0.75 },
  { ruta: "/reto", t: "6 · Reto «¿Humano o IA?»", d: "Que el profesor clasifique tres recortes y compare con la red.", min: 0.5 },
  { ruta: "/galeria", t: "7 · Cierre", d: "Los cuásares que SothiX clasifica se alimentan de agujeros negros como estos. Un candidato no es un descubrimiento.", min: 0.5 },
];
const Ctx = createContext<{ iniciar: () => void }>({ iniciar: () => {} });
export const usePresentacion = () => useContext(Ctx);

/** Modo presentación: guion de 5 minutos para quien presenta. Avanza solo cuando se pulsa «Siguiente». */
export function ProveedorPresentacion({ children }: { children: ReactNode }) {
  const [i, setI] = useState<number | null>(null);
  const [inicio, setInicio] = useState(0);
  const [ahora, setAhora] = useState(Date.now());
  const ir = useNavigate();
  useEffect(() => { if (i !== null) ir(PASOS[i].ruta); }, [i, ir]);
  useEffect(() => { if (i === null) return; const t = setInterval(() => setAhora(Date.now()), 1000); return () => clearInterval(t); }, [i]);
  const seg = Math.floor((ahora - inicio) / 1000);
  return (
    <Ctx.Provider value={{ iniciar: () => { setInicio(Date.now()); setAhora(Date.now()); setI(0); } }}>
      {children}
      {i !== null && (
        <aside className="glass presentacion" aria-label="Modo presentación" aria-live="polite">
          <div className="cabecera"><strong>{PASOS[i].t}</strong><span className="pista mono">{Math.floor(seg / 60)}:{String(seg % 60).padStart(2, "0")} / 5:00</span></div>
          <p style={{ margin: "6px 0" }}>{PASOS[i].d}</p>
          <div className="fila-botones" style={{ marginTop: 6 }}>
            <button className="btn" onClick={() => setI(null)}>Salir</button>
            <button className="btn" onClick={() => setI(Math.max(0, i - 1))} disabled={i === 0}>←</button>
            {i < PASOS.length - 1 ? <button className="btn primary" onClick={() => setI(i + 1)}>Siguiente →</button> : <button className="btn primary" onClick={() => setI(null)}>Terminar</button>}
          </div>
        </aside>
      )}
    </Ctx.Provider>
  );
}
