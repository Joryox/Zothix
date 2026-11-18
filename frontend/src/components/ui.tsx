import type { ReactNode } from "react";
import type { MateriaClave } from "../api";

const NOMBRES: Record<MateriaClave, string> = { IA: "Inteligencia artificial", VCML: "Visión y ML" };

/** Etiqueta discreta que dice a qué materia pertenece cada parte. */
export function Materia({ m }: { m: MateriaClave }) {
  return <span className={`materia ${m}`} title={m === "IA" ? "Materia: Inteligencia artificial" : "Materia: Visión por computadora y machine learning"}>{NOMBRES[m]}</span>;
}

/** Lo técnico queda disponible, pero plegado. */
export function Tecnico({ children, titulo = "Ver detalle técnico" }: { children: ReactNode; titulo?: string }) {
  return <details className="tecnico"><summary>{titulo}</summary>{children}</details>;
}

export function ComoLeer({ titulo = "Cómo leer esto", children }: { titulo?: string; children: ReactNode }) {
  return <div className="comoleer" role="note"><strong>{titulo}</strong>{children}</div>;
}

export function Medidor({ valor, etiqueta }: { valor: number; etiqueta: string }) {
  return (
    <div>
      <div className="gauge" role="meter" aria-valuemin={0} aria-valuemax={1} aria-valuenow={valor} aria-label={etiqueta}>
        <i style={{ width: `${Math.max(2, Math.min(100, valor * 100))}%` }} />
      </div>
    </div>
  );
}

export function Cabecera({ titulo, materia, children }: { titulo: string; materia?: MateriaClave; children?: ReactNode }) {
  return <div className="cabecera"><h2>{titulo}</h2><span style={{ display: "flex", gap: 8, alignItems: "center" }}>{children}{materia && <Materia m={materia} />}</span></div>;
}
