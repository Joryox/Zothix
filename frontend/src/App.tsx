import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { lazy, Suspense, useEffect, useState } from "react";
import { BrowserRouter, Route, Routes, useLocation, NavLink } from "react-router-dom";
import { Splash } from "./components/Cargando";
import { Logo, ProveedorTema, useTema } from "./components/Tema";
import { T } from "./textos";

const CAPTURA = new URLSearchParams(window.location.search).has("captura"); // modo para fotografiar sin animaciones

const Panel = lazy(() => import("./pages/Panel"));
const Candidato = lazy(() => import("./pages/Candidato"));
const Plan = lazy(() => import("./pages/Plan"));
const Modelos = lazy(() => import("./pages/Modelos"));

function Barra() {
  const { modo, alternar } = useTema();
  return (
    <header className="glass topbar">
      <NavLink to="/" aria-label="SothiX, inicio"><Logo /></NavLink>
      <nav className="nav" aria-label="Principal">
        <NavLink to="/" end>{T.nav.panel}</NavLink>
        <NavLink to="/plan">{T.nav.plan}</NavLink>
        <NavLink to="/modelos">{T.nav.modelos}</NavLink>
      </nav>
      <button className="btn" onClick={alternar} aria-pressed={modo === "light"}>{modo === "dark" ? T.tema.claro : T.tema.oscuro}</button>
    </header>
  );
}

function Rutas() {
  const loc = useLocation();
  return (
    <AnimatePresence mode="wait">
      <motion.main key={loc.pathname} className="shell" style={{ transformPerspective: 1200 }}
        initial={CAPTURA ? false : { opacity: 0, rotateX: 4, y: 24, filter: "blur(8px)" }}
        animate={{ opacity: 1, rotateX: 0, y: 0, filter: "blur(0px)" }}
        exit={{ opacity: 0, rotateX: -3, y: -12, filter: "blur(6px)" }}
        transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}>
        <Suspense fallback={<p className="muted">{T.cargando}</p>}>
          <Routes location={loc}>
            <Route path="/" element={<Panel />} />
            <Route path="/candidato/:id" element={<Candidato />} />
            <Route path="/plan" element={<Plan />} />
            <Route path="/modelos" element={<Modelos />} />
          </Routes>
        </Suspense>
      </motion.main>
    </AnimatePresence>
  );
}

export default function App() {
  const [listo, setListo] = useState(CAPTURA);
  useEffect(() => { const t = setTimeout(() => setListo(true), 700); return () => clearTimeout(t); }, []);
  return (
    <MotionConfig reducedMotion={CAPTURA ? "always" : "user"}>
      <ProveedorTema>
        <AnimatePresence>{!listo && <motion.div key="s" exit={{ opacity: 0 }} transition={{ duration: 0.4 }}><Splash /></motion.div>}</AnimatePresence>
        <BrowserRouter><Barra /><Rutas /></BrowserRouter>
      </ProveedorTema>
    </MotionConfig>
  );
}
