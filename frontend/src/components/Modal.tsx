import { useEffect, useId, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";

const ENFOCABLES = 'a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])';
const CAMPOS = "input:not([disabled]), select, textarea";

/** Ventana emergente accesible: se cierra con Esc o tocando fuera, atrapa el foco y lo devuelve al cerrar. Al abrir, el
 *  foco va al primer campo donde se escribe (o al primer botón, si no hay campos). */
export function Modal({ abierto, cerrar, titulo, children, ancho = 560, pie }: {
  abierto: boolean; cerrar: () => void; titulo: string; children: ReactNode; ancho?: number; pie?: ReactNode;
}) {
  const caja = useRef<HTMLDivElement>(null);
  const id = useId();
  // `cerrar` es una función nueva cada vez que se dibuja la ventana, o sea, con cada letra. Se guarda aparte para que el
  // efecto de abajo corra solo al abrir: si corriera otra vez, le quitaría el foco al campo y bajaría el teclado.
  const alCerrar = useRef(cerrar);
  useEffect(() => { alCerrar.current = cerrar; });
  useEffect(() => {
    if (!abierto) return;
    const antes = document.activeElement as HTMLElement | null;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const t = setTimeout(() => (caja.current?.querySelector<HTMLElement>(CAMPOS) ?? caja.current?.querySelector<HTMLElement>(ENFOCABLES)
      ?? caja.current)?.focus(), 20);
    const tecla = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.stopPropagation(); alCerrar.current(); return; }
      if (e.key !== "Tab" || !caja.current) return;
      const els = Array.from(caja.current.querySelectorAll<HTMLElement>(ENFOCABLES));
      if (!els.length) return;
      const [primero, ultimo] = [els[0], els[els.length - 1]];
      if (e.shiftKey && document.activeElement === primero) { e.preventDefault(); ultimo.focus(); }
      else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primero.focus(); }
    };
    document.addEventListener("keydown", tecla, true);
    return () => { clearTimeout(t); document.removeEventListener("keydown", tecla, true); document.body.style.overflow = overflow; antes?.focus?.(); };
  }, [abierto]);
  if (!abierto) return null;
  return createPortal(
    <div className="modal-fondo" onMouseDown={(e) => { if (e.target === e.currentTarget) cerrar(); }}>
      <div ref={caja} className="glass modal" role="dialog" aria-modal="true" aria-labelledby={id} tabIndex={-1} style={{ maxWidth: ancho }}>
        <div className="modal-cabeza">
          <h2 id={id}>{titulo}</h2>
          <button className="btn cerrar" onClick={cerrar} aria-label="Cerrar">✕</button>
        </div>
        <div className="modal-cuerpo">{children}</div>
        {pie && <div className="fila-botones">{pie}</div>}
      </div>
    </div>,
    document.body,
  );
}
