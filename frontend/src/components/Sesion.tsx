import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { enviar, obtener } from "../api";
import { Modal } from "./Modal";

interface Usuario { usuario: string; nombre: string }
interface Ctx { usuario: Usuario | null; abrir: () => void; salir: () => Promise<void> }
const SesionCtx = createContext<Ctx>({ usuario: null, abrir: () => {}, salir: async () => {} });
export const useSesion = () => useContext(SesionCtx);

/** Mirar es libre; la sesión solo sirve para marcar candidatos como revisados o descartados. */
export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [abierto, setAbierto] = useState(false);
  const [u, setU] = useState(""); const [c, setC] = useState(""); const [error, setError] = useState("");
  useEffect(() => { obtener<Usuario>("/auth/yo").then(setUsuario).catch(() => setUsuario(null)); }, []);
  const salir = useCallback(async () => { await enviar("/auth/salir").catch(() => null); setUsuario(null); }, []);
  const entrar = async (e: React.FormEvent) => {
    e.preventDefault(); setError("");
    try { setUsuario(await enviar<Usuario>("/auth/entrar", { usuario: u, contrasena: c })); setAbierto(false); setC(""); }
    catch (err) { setError((err as Error).message); }
  };
  return (
    <SesionCtx.Provider value={{ usuario, abrir: () => setAbierto(true), salir }}>
      {children}
      <Modal abierto={abierto} cerrar={() => setAbierto(false)} titulo="Iniciar sesión">
        <form onSubmit={entrar}>
          <p className="muted">Solo hace falta para marcar candidatos como revisados o descartados. Para mirar, no.</p>
          <label className="campo">Usuario<input type="text" autoComplete="username" value={u} onChange={(e) => setU(e.target.value)} required /></label>
          <label className="campo">Contraseña<input type="password" autoComplete="current-password" value={c} onChange={(e) => setC(e.target.value)} required /></label>
          {error && <p className="mal" role="alert">{error}</p>}
          <div className="fila-botones"><button type="button" className="btn" onClick={() => setAbierto(false)}>Cancelar</button><button className="btn primary">Entrar</button></div>
        </form>
      </Modal>
    </SesionCtx.Provider>
  );
}
