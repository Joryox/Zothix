import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";

// Guion de 5 minutos: 6 pasos (la suma de `min` es 5).
const PASOS = [
  { ruta: "/tu-cielo", t: "1 · Mira tu cielo", d: "Sube una foto o un ejemplo. Visión por computadora cuenta estrellas, la lógica difusa da el índice de cielo oscuro y astropy calcula qué hay arriba. Sin internet.", min: 1 },
  { ruta: "/panel", t: "2 · Las supernovas por revisar", d: "Nadie puede revisar cientos de miles de alertas por noche: SothiX ordena las que merecen una mirada y arma el plan de esta noche.", min: 0.75 },
  { ruta: "/como-funciona", t: "3 · Dónde está cada materia", d: "Pasos 1–4: Visión y ML (red neuronal, Grad-CAM, curvas, rarezas). Pasos 5–7: IA (reglas, Bayes, lógica difusa, búsqueda). Abajo, los modelos medidos.", min: 1.25 },
  { ruta: "/explorador", t: "4 · El cielo real", d: "«Volar hasta» el primer candidato y «El cielo de esta noche» desde Cananea: horizonte, Luna y observables ahora.", min: 0.75 },
  { ruta: "/vivo", t: "5 · El sistema trabajando", d: "«Ingerir de ZTF»: peticiones reales a ALeRCE (o alertas guardadas si no hay red), inferencias y el objeto nuevo en la bitácora.", min: 0.5 },
  { ruta: "/preguntale", t: "6 · Pregúntale a SothiX", d: "«¿Qué miro esta noche desde Cananea?» y «¿Dónde está la IA?». Un candidato no es un descubrimiento.", min: 0.75 },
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
          <p>{PASOS[i].d}</p>
          <div className="fila-botones">
            <button className="btn" onClick={() => setI(null)}>Salir</button>
            <button className="btn" onClick={() => setI(Math.max(0, i - 1))} disabled={i === 0}>←</button>
            {i < PASOS.length - 1 ? <button className="btn primary" onClick={() => setI(i + 1)}>Siguiente →</button> : <button className="btn primary" onClick={() => setI(null)}>Terminar</button>}
          </div>
        </aside>
      )}
    </Ctx.Provider>
  );
}
