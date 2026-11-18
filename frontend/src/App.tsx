import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { lazy, Suspense, useEffect, useState } from "react";
import { BrowserRouter, Route, Routes, useLocation, NavLink } from "react-router-dom";
import { Bienvenida, yaVista } from "./components/Bienvenida";
import { Splash } from "./components/Cargando";
import { ProveedorSesion, useSesion } from "./components/Sesion";
import { Logo, ProveedorTema, useTema } from "./components/Tema";
import { T } from "./textos";

const CAPTURA = new URLSearchParams(window.location.search).has("captura"); // modo para fotografiar sin animaciones

const Panel = lazy(() => import("./pages/Panel"));
const Candidato = lazy(() => import("./pages/Candidato"));
const Plan = lazy(() => import("./pages/Plan"));
const Modelos = lazy(() => import("./pages/Modelos"));
const ComoPiensa = lazy(() => import("./pages/ComoPiensa"));
const Mapa = lazy(() => import("./pages/Mapa"));
const Reto = lazy(() => import("./pages/Reto"));
const Glosario = lazy(() => import("./pages/Glosario"));

function Barra({ ayuda }: { ayuda: () => void }) {
  const { modo, alternar } = useTema();
  const { usuario, abrir, salir } = useSesion();
  return (
    <header className="glass topbar">
      <NavLink to="/" aria-label="SothiX, inicio"><Logo /></NavLink>
      <nav className="nav" aria-label="Principal">
        <NavLink to="/" end>{T.nav.panel}</NavLink>
        <NavLink to="/como-piensa">{T.nav.piensa}</NavLink>
        <NavLink to="/mapa">{T.nav.mapa}</NavLink>
        <NavLink to="/plan">{T.nav.plan}</NavLink>
        <NavLink to="/modelos">{T.nav.modelos}</NavLink>
        <NavLink to="/reto">{T.nav.reto}</NavLink>
        <NavLink to="/glosario">{T.nav.glosario}</NavLink>
      </nav>
      <button className="btn" onClick={ayuda} aria-label="Abrir la guía de bienvenida" title="Guía de bienvenida">?</button>
      {usuario ? <button className="btn" onClick={salir} title={`Sesión de ${usuario.nombre}`}>Salir</button> : <button className="btn" onClick={abrir}>Entrar</button>}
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
            <Route path="/como-piensa" element={<ComoPiensa />} />
            <Route path="/mapa" element={<Mapa />} />
            <Route path="/reto" element={<Reto />} />
            <Route path="/glosario" element={<Glosario />} />
          </Routes>
        </Suspense>
      </motion.main>
    </AnimatePresence>
  );
}

export default function App() {
  const [listo, setListo] = useState(CAPTURA);
  const [guia, setGuia] = useState(false);
  useEffect(() => { if (!CAPTURA && !yaVista()) { const t = setTimeout(() => setGuia(true), 900); return () => clearTimeout(t); } }, []);
  useEffect(() => { const t = setTimeout(() => setListo(true), 700); return () => clearTimeout(t); }, []);
  return (
    <MotionConfig reducedMotion={CAPTURA ? "always" : "user"}>
      <ProveedorTema>
        <AnimatePresence>{!listo && <motion.div key="s" exit={{ opacity: 0 }} transition={{ duration: 0.4 }}><Splash /></motion.div>}</AnimatePresence>
        <ProveedorSesion>
          <BrowserRouter><Barra ayuda={() => setGuia(true)} /><Rutas /></BrowserRouter>
          <Bienvenida abierta={guia} cerrar={() => setGuia(false)} />
        </ProveedorSesion>
      </ProveedorTema>
    </MotionConfig>
  );
}
