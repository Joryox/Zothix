import { animate, useMotionValue, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";

export function Contador({ valor }: { valor: number }) {
  const reducir = useReducedMotion();
  const mv = useMotionValue(0);
  const [txt, setTxt] = useState(reducir ? valor.toLocaleString("es-MX") : "0");
  useEffect(() => {
    if (reducir) { setTxt(valor.toLocaleString("es-MX")); return; }
    const c = animate(mv, valor, { duration: 1.2, ease: [0.22, 1, 0.36, 1], onUpdate: (v) => setTxt(Math.round(v).toLocaleString("es-MX")) });
    return () => c.stop();
  }, [valor, reducir, mv]);
  return <span>{txt}</span>;
}
