import type { ReactNode } from "react";
import type { MateriaClave } from "../api";

const NOMBRES: Record<MateriaClave, string> = { IA: "Inteligencia artificial", VCML: "Visión y ML" };

/** Encabezado de cada página: el título y UNA línea. */
export function Titulo({ titulo, children }: { titulo: string; children?: ReactNode }) {
  return <header className="titulo"><h1>{titulo}</h1>{children && <p className="muted">{children}</p>}</header>;
}

/** Etiqueta discreta que dice a qué materia pertenece cada parte. */
export function Materia({ m }: { m: MateriaClave }) {
  return <span className="materia" title={m === "IA" ? "Materia: Inteligencia artificial" : "Materia: Visión por computadora y machine learning"}>{NOMBRES[m]}</span>;
}

/** Lo técnico queda disponible, pero plegado (solo en «Cómo funciona» y en la ficha del candidato). */
export function Tecnico({ children, titulo = "Ver detalle técnico" }: { children: ReactNode; titulo?: string }) {
  return <details className="tecnico"><summary>{titulo}</summary>{children}</details>;
}

export function Medidor({ valor, etiqueta }: { valor: number; etiqueta: string }) {
  return (
    <div className="gauge" role="meter" aria-valuemin={0} aria-valuemax={1} aria-valuenow={valor} aria-label={etiqueta}>
      <i style={{ width: `${Math.max(2, Math.min(100, valor * 100))}%` }} />
    </div>
  );
}

/** Título de una tarjeta, con su materia a la derecha. */
export function Cabecera({ titulo, materia, children }: { titulo: string; materia?: MateriaClave; children?: ReactNode }) {
  return <div className="cabecera"><h2>{titulo}</h2>{children}{materia && <Materia m={materia} />}</div>;
}
