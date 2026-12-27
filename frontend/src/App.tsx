import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { Splash } from "./components/Cargando";
import { ProveedorSesion, useSesion } from "./components/Sesion";
import { Logo, ProveedorTema, useTema } from "./components/Tema";
import { T } from "./textos";

const CAPTURA = new URLSearchParams(window.location.search).has("captura"); // modo para fotografiar sin animaciones

// Las 6 pantallas. Cada una se descarga del servidor solo cuando se abre.
const Inicio = lazy(() => import("./pages/Inicio"));
const Apuntar = lazy(() => import("./pages/Apuntar"));
const Analizar = lazy(() => import("./pages/Analizar"));
const Planetario = lazy(() => import("./pages/Planetario"));
const ComoFunciona = lazy(() => import("./pages/ComoFunciona"));
const Entrenamiento = lazy(() => import("./pages/Entrenamiento"));

/** Menú «Más» del equipo, con sesión: el admin, los ajustes y salir. Sin sesión, que es lo normal, queda solo el botón de
 *  modo claro u oscuro. Se cierra al elegir algo, al tocar fuera o con Esc. */
function MenuMas() {
  const [abierto, setAbierto] = useState(false);
  const { modo, alternar } = useTema();
  const { usuario, salir } = useSesion();
  const loc = useLocation();
  const caja = useRef<HTMLDivElement>(null);
  useEffect(() => { setAbierto(false); }, [loc.pathname]);
  useEffect(() => {
    if (!abierto) return;
    const fuera = (e: MouseEvent) => { if (!caja.current?.contains(e.target as Node)) setAbierto(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setAbierto(false); };
    document.addEventListener("mousedown", fuera); document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", fuera); document.removeEventListener("keydown", esc); };
  }, [abierto]);
  const y = (accion: () => void) => () => { setAbierto(false); accion(); };
  const otroModo = modo === "dark" ? "Modo claro" : "Modo oscuro";
  if (!usuario) return <div className="mas"><button className="btn" onClick={alternar}>{otroModo}</button></div>;
  return (
    <div className="mas" ref={caja}>
      <button className="btn" aria-expanded={abierto} aria-controls="menu-mas" onClick={() => setAbierto(!abierto)}>Más ▾</button>
      {abierto && (
        <div id="menu-mas" className="glass mas-menu">
          <nav aria-label="Más páginas">
            <NavLink to="/entrenamiento">Fotos de entrenamiento</NavLink>
            {usuario.admin && <a href="/api/admin/">Administración (Django)</a>}
          </nav>
          <hr />
          <button onClick={y(alternar)}>{otroModo}</button>
          <button onClick={y(salir)}>Salir ({usuario.nombre})</button>
        </div>
      )}
    </div>
  );
}

function Barra() {
  return (
    <header className="glass topbar">
      <NavLink to="/" className="marca" aria-label="SothiX, inicio"><Logo /></NavLink>
      <nav className="nav" aria-label="Principal">
        <NavLink to="/analizar">Analizar</NavLink>
        <NavLink to="/planetario">Planetario</NavLink>
        <NavLink to="/como-funciona">Cómo funciona</NavLink>
      </nav>
      <MenuMas />
    </header>
  );
}

/** El sistema se usa sin cuenta. Solo el equipo entra, para marcar las fotos con las que aprende la red. */
function Pie() {
  return <footer className="pie"><Link to="/entrenamiento">Zona del equipo</Link></footer>;
}

function NoExiste() {
  return (
    <section className="glass hero">
      <h1>Esta página no existe</h1>
      <p className="muted">Revisa la dirección o vuelve al inicio.</p>
      <Link className="btn primary grande" to="/">Volver al inicio</Link>
    </section>
  );
}

function Rutas() {
  const loc = useLocation();
  return (
    <AnimatePresence mode="wait">
      <motion.main key={loc.pathname} className="shell"
        initial={CAPTURA ? false : { opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}>
        <Suspense fallback={<p className="muted">{T.cargando}</p>}>
          <Routes location={loc}>
            <Route path="/" element={<Inicio />} />
            <Route path="/apuntar" element={<Apuntar />} />
            <Route path="/analizar" element={<Analizar />} />
            <Route path="/planetario" element={<Planetario />} />
            <Route path="/como-funciona" element={<ComoFunciona />} />
            <Route path="/entrenamiento" element={<Entrenamiento />} />
            <Route path="/entrenamiento/:id" element={<Entrenamiento />} />
            <Route path="*" element={<NoExiste />} />
          </Routes>
        </Suspense>
      </motion.main>
    </AnimatePresence>
  );
}

export default function App() {
  const [listo, setListo] = useState(CAPTURA);
  useEffect(() => { const t = setTimeout(() => setListo(true), 600); return () => clearTimeout(t); }, []);
  return (
    <MotionConfig reducedMotion={CAPTURA ? "always" : "user"}>
      <ProveedorTema>
        <AnimatePresence>{!listo && <motion.div key="s" exit={{ opacity: 0 }} transition={{ duration: 0.4 }}><Splash /></motion.div>}</AnimatePresence>
        <ProveedorSesion>
          <BrowserRouter><Barra /><Rutas /><Pie /></BrowserRouter>
        </ProveedorSesion>
      </ProveedorTema>
    </MotionConfig>
  );
}
