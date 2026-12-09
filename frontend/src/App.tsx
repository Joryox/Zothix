import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { BrowserRouter, Route, Routes, useLocation, NavLink } from "react-router-dom";
import { Bienvenida, yaVista } from "./components/Bienvenida";
import { Splash } from "./components/Cargando";
import { ProveedorPresentacion, usePresentacion } from "./components/Presentacion";
import { ProveedorSesion, useSesion } from "./components/Sesion";
import { ProveedorVivo, useVivo } from "./components/Vivo";
import { EstadoLocal } from "./components/EstadoLocal";
import { ProveedorVocab } from "./components/Vocab";
import { Logo, ProveedorTema, useTema } from "./components/Tema";
import { T } from "./textos";

const CAPTURA = new URLSearchParams(window.location.search).has("captura"); // modo para fotografiar sin animaciones

const Inicio = lazy(() => import("./pages/Inicio"));
const Panel = lazy(() => import("./pages/Panel"));
const Candidato = lazy(() => import("./pages/Candidato"));
const Plan = lazy(() => import("./pages/Plan"));
const Modelos = lazy(() => import("./pages/Modelos"));
const ComoPiensa = lazy(() => import("./pages/ComoPiensa"));
const Mapa = lazy(() => import("./pages/Mapa"));
const Reto = lazy(() => import("./pages/Reto"));
const Glosario = lazy(() => import("./pages/Glosario"));
const Vivo = lazy(() => import("./pages/Vivo"));
const Explorador = lazy(() => import("./pages/Explorador"));
const Galeria = lazy(() => import("./pages/Galeria"));
const Preguntale = lazy(() => import("./pages/Preguntale"));
const TuCielo = lazy(() => import("./pages/TuCielo"));

function MenuMas() {
  const [abierto, setAbierto] = useState(false);
  const { iniciar } = usePresentacion();
  const presentar = () => { setAbierto(false); iniciar(); };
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
  return (
    <div className="mas" ref={caja}>
      <button className="btn" aria-expanded={abierto} aria-controls="menu-mas" onClick={() => setAbierto(!abierto)}>Más ▾</button>
      {abierto && (
        <nav id="menu-mas" className="glass mas-menu nav" aria-label="Más páginas">
          <p className="mas-grupo">Cómo funciona</p>
          <NavLink to="/como-piensa">{T.nav.piensa}</NavLink>
          <NavLink to="/modelos">{T.nav.modelos}</NavLink>
          <NavLink to="/mapa">{T.nav.mapa}</NavLink>
          <p className="mas-grupo">Explorar</p>
          <NavLink to="/explorador">Explorador del cielo</NavLink>
          <NavLink to="/vivo">En vivo</NavLink>
          <NavLink to="/plan">{T.nav.plan}</NavLink>
          <NavLink to="/galeria">Agujeros negros</NavLink>
          <p className="mas-grupo">Jugar y aprender</p>
          <NavLink to="/reto">{T.nav.reto}</NavLink>
          <NavLink to="/glosario">{T.nav.glosario}</NavLink>
          <button className="btn" onClick={presentar} style={{ marginTop: 6 }}>▶ Modo presentación (5 min)</button>
        </nav>
      )}
    </div>
  );
}

function Barra({ ayuda }: { ayuda: () => void }) {
  const { modo, alternar } = useTema();
  const { usuario, abrir, salir } = useSesion();
  const vivo = useVivo();
  return (
    <header className="glass topbar">
      <NavLink to="/" aria-label="SothiX, inicio"><Logo /></NavLink>
      <nav className="nav" aria-label="Principal">
        <NavLink to="/tu-cielo">Mira tu cielo</NavLink>
        <NavLink to="/panel">Supernovas</NavLink>
        <NavLink to="/preguntale">Pregúntale</NavLink>
      </nav>
      <MenuMas />
      <NavLink to="/vivo" className={`indicador-vivo ${vivo.conectado ? "on" : ""}`} title="Centro de control en vivo" aria-label={vivo.conectado ? `En vivo: ${vivo.porMinuto} eventos en el último minuto` : "Sin conexión en vivo"}>{vivo.conectado ? `● ${vivo.porMinuto}/min` : "○ en vivo"}</NavLink>
      <button className="btn" onClick={ayuda} aria-label="Abrir la guía de bienvenida" title="Guía de bienvenida">?</button>
      {usuario ? <button className="btn" onClick={salir} title={`Sesión de ${usuario.nombre}`}>Salir</button> : <button className="btn" onClick={abrir}>Entrar</button>}
      <button className="btn" onClick={alternar} aria-pressed={modo === "light"} aria-label={modo === "dark" ? T.tema.claro : T.tema.oscuro} title={modo === "dark" ? T.tema.claro : T.tema.oscuro}>{modo === "dark" ? "☀" : "☾"}</button>
    </header>
  );
}

function Rutas() {
  const loc = useLocation();
  return (
    <AnimatePresence mode="wait">
      <motion.main key={loc.pathname} className="shell" 
        initial={CAPTURA ? false : { opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}>
        <EstadoLocal />
        <Suspense fallback={<p className="muted">{T.cargando}</p>}>
          <Routes location={loc}>
            <Route path="/" element={<Inicio />} />
            <Route path="/panel" element={<Panel />} />
            <Route path="/candidato/:id" element={<Candidato />} />
            <Route path="/plan" element={<Plan />} />
            <Route path="/modelos" element={<Modelos />} />
            <Route path="/como-piensa" element={<ComoPiensa />} />
            <Route path="/mapa" element={<Mapa />} />
            <Route path="/reto" element={<Reto />} />
            <Route path="/glosario" element={<Glosario />} />
            <Route path="/vivo" element={<Vivo />} />
            <Route path="/explorador" element={<Explorador />} />
            <Route path="/galeria" element={<Galeria />} />
            <Route path="/preguntale" element={<Preguntale />} />
            <Route path="/tu-cielo" element={<TuCielo />} />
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
