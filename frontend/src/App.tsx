import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { BrowserRouter, Navigate, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { Bienvenida, yaVista } from "./components/Bienvenida";
import { Splash } from "./components/Cargando";
import { EstadoLocal } from "./components/EstadoLocal";
import { ProveedorPresentacion, usePresentacion } from "./components/Presentacion";
import { ProveedorSesion, useSesion } from "./components/Sesion";
import { Logo, ProveedorTema, useTema } from "./components/Tema";
import { ProveedorVivo, useVivo } from "./components/Vivo";
import { ProveedorVocab } from "./components/Vocab";
import { T } from "./textos";

const CAPTURA = new URLSearchParams(window.location.search).has("captura"); // modo para fotografiar sin animaciones

// Las 8 páginas. Cada una se descarga solo cuando se abre.
const Inicio = lazy(() => import("./pages/Inicio"));
const TuCielo = lazy(() => import("./pages/TuCielo"));
const Panel = lazy(() => import("./pages/Panel"));
const Candidato = lazy(() => import("./pages/Candidato"));
const Explorador = lazy(() => import("./pages/Explorador"));
const Preguntale = lazy(() => import("./pages/Preguntale"));
const ComoPiensa = lazy(() => import("./pages/ComoPiensa"));
const Vivo = lazy(() => import("./pages/Vivo"));

/** Menú «Más»: las otras tres páginas y los ajustes. Se cierra al elegir algo, al tocar fuera o con Esc. */
function MenuMas({ ayuda }: { ayuda: () => void }) {
  const [abierto, setAbierto] = useState(false);
  const { iniciar } = usePresentacion();
  const { modo, alternar } = useTema();
  const { usuario, abrir, salir } = useSesion();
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
  const y = (accion: () => void) => () => { setAbierto(false); accion(); }; // cierra el menú y hace la acción
  return (
    <div className="mas" ref={caja}>
      <button className="btn" aria-expanded={abierto} aria-controls="menu-mas" onClick={() => setAbierto(!abierto)}>Más ▾</button>
      {abierto && (
        <div id="menu-mas" className="glass mas-menu">
          <nav aria-label="Más páginas">
            <NavLink to="/como-funciona">Cómo funciona</NavLink>
            <NavLink to="/explorador">Explorador</NavLink>
            <NavLink to="/vivo">En vivo</NavLink>
          </nav>
          <hr />
          <button onClick={y(iniciar)}>Modo presentación (5 min)</button>
          <button onClick={y(ayuda)}>Guía de bienvenida</button>
          <button onClick={y(alternar)}>{modo === "dark" ? "Modo claro" : "Modo oscuro"}</button>
          <button onClick={y(usuario ? salir : abrir)}>{usuario ? `Salir (${usuario.nombre})` : "Entrar"}</button>
        </div>
      )}
    </div>
  );
}

function Barra({ ayuda }: { ayuda: () => void }) {
  const vivo = useVivo();
  return (
    <header className="glass topbar">
      <NavLink to="/" className="marca" aria-label="SothiX, inicio"><Logo /></NavLink>
      <nav className="nav" aria-label="Principal">
        <NavLink to="/tu-cielo">Mira tu cielo</NavLink>
        <NavLink to="/panel">Supernovas</NavLink>
        <NavLink to="/preguntale">Pregúntale</NavLink>
      </nav>
      <NavLink to="/vivo" className={`indicador-vivo ${vivo.conectado ? "on" : ""}`} title="Centro de control en vivo"
        aria-label={vivo.conectado ? `En vivo: ${vivo.porMinuto} eventos en el último minuto` : "Sin conexión en vivo"}>
        {vivo.conectado ? `● ${vivo.porMinuto}/min` : "○ en vivo"}
      </NavLink>
      <MenuMas ayuda={ayuda} />
    </header>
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
        <EstadoLocal />
        <Suspense fallback={<p className="muted">{T.cargando}</p>}>
          <Routes location={loc}>
            <Route path="/" element={<Inicio />} />
            <Route path="/tu-cielo" element={<TuCielo />} />
            <Route path="/panel" element={<Panel />} />
            <Route path="/candidato/:id" element={<Candidato />} />
            <Route path="/explorador" element={<Explorador />} />
            <Route path="/preguntale" element={<Preguntale />} />
            <Route path="/como-funciona" element={<ComoPiensa />} />
            <Route path="/vivo" element={<Vivo />} />
            <Route path="/como-piensa" element={<Navigate to="/como-funciona" replace />} />  {/* dirección vieja */}
            <Route path="*" element={<Navigate to="/" replace />} />  {/* cualquier otra dirección (p. ej. una página que ya no existe) → portada */}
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
        <ProveedorVocab><ProveedorVivo><ProveedorSesion>
          <BrowserRouter><ProveedorPresentacion><Barra ayuda={() => setGuia(true)} /><Rutas /></ProveedorPresentacion></BrowserRouter>
          <Bienvenida abierta={guia} cerrar={() => setGuia(false)} />
        </ProveedorSesion></ProveedorVivo></ProveedorVocab>
      </ProveedorTema>
    </MotionConfig>
  );
}
