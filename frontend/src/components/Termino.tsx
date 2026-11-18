import { useState, type ReactNode } from "react";
import { Modal } from "./Modal";
import { useVocab } from "./Vocab";

/** Palabra técnica que al tocarla abre su definición del glosario. */
export function Termino({ t, children }: { t: string; children?: ReactNode }) {
  const v = useVocab();
  const [abierto, setAbierto] = useState(false);
  const def = v?.glosario.find((g) => g.t.toLowerCase().startsWith(t.toLowerCase()));
  const clase = v?.clases[t];
  const texto = def?.d ?? clase?.que_es;
  if (!texto) return <>{children ?? t}</>;
  return (
    <>
      <button type="button" className="termino" onClick={() => setAbierto(true)} aria-haspopup="dialog">{children ?? t}</button>
      <Modal abierto={abierto} cerrar={() => setAbierto(false)} titulo={def?.t ?? clase?.es ?? t}>
        <p>{texto}</p>
        <p className="pista">Del glosario de SothiX.</p>
      </Modal>
    </>
  );
}

/** Botón «?» que abre una explicación. */
export function Explica({ titulo, children }: { titulo: string; children: ReactNode }) {
  const [abierto, setAbierto] = useState(false);
  return (
    <>
      <button type="button" className="btn ayuda" onClick={() => setAbierto(true)} aria-label={`Qué es: ${titulo}`} title={`Qué es: ${titulo}`}>?</button>
      <Modal abierto={abierto} cerrar={() => setAbierto(false)} titulo={titulo}>{children}</Modal>
    </>
  );
}
