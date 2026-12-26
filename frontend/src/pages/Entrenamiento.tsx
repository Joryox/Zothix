import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ESCENAS, ErrorApi, enviarArchivos, obtener, type FotoEntrenamiento } from "../api";
import { Etiquetador } from "../components/Etiquetador";
import { useSesion } from "../components/Sesion";
import { Titulo } from "../components/ui";
import { direccion, useSensores } from "../sensores";

interface Lista {
  resumen: { total: number; revisadas: number; prueba: number; escenas: Record<string, number> };
  fotos: FotoEntrenamiento[];
}

/** Las que todavía no revisa nadie del equipo; primero las de prueba, porque con ellas se mide el modelo. */
const porRevisar = (fotos: FotoEntrenamiento[]) =>
  fotos.filter((f) => !f.revisada_por).sort((a, b) => Number(b.conjunto === "prueba") - Number(a.conjunto === "prueba"));

function Subir({ subida }: { subida: (f: FotoEntrenamiento) => void }) {
  const [escena, setEscena] = useState("despejado");
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const sens = useSensores();
  const enviarFoto = async (archivo: File | null, conSensores: boolean) => {
    if (!archivo) return;
    const datos = new FormData();
    datos.append("foto", archivo); datos.append("escena", escena);
    if (conSensores && sens.rumbo != null && sens.altura != null) {
      datos.append("rumbo", String(sens.rumbo)); datos.append("altura", String(sens.altura));
      if (sens.giro != null) datos.append("giro", String(sens.giro));
    }
    setOcupado(true); setError(null);
    try { subida(await enviarArchivos<FotoEntrenamiento>("/entrenamiento/fotos", datos)); }
    catch (e) { setError(e instanceof ErrorApi ? e.message : "No se pudo subir la foto."); }
    setOcupado(false);
  };
  return (
    <section className="glass card" aria-labelledby="subir">
      <h2 id="subir">Agregar una foto</h2>
      <p className="pista">Se guarda reducida a 1024 px y sin sus metadatos (se borra el GPS). El modelo propone qué es cielo y tú lo corriges.</p>
      <div className="fila-botones">
        <label className="campo en-linea">Tipo de foto
          <select value={escena} onChange={(e) => setEscena(e.target.value)}>
            {Object.entries(ESCENAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label className="btn">
          Elegir archivo
          <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" disabled={ocupado}
            onChange={(e) => { void enviarFoto(e.target.files?.[0] ?? null, false); e.target.value = ""; }} />
        </label>
        <label className="btn primary camara-linea" onClick={() => { void sens.activar(); }}>
          Tomar con la cámara
          <input type="file" accept="image/*" capture="environment" className="sr-only" disabled={ocupado}
            onChange={(e) => { void enviarFoto(e.target.files?.[0] ?? null, true); e.target.value = ""; }} />
        </label>
      </div>
      {sens.activos && <p className="pista">{sens.rumbo != null ? `Brújula: ${sens.rumbo}° (${direccion(sens.rumbo)}), ${sens.altura}° hacia arriba` : "Buscando la brújula…"}</p>}
      {ocupado && <p className="pista" role="status">Subiendo y proponiendo las marcas…</p>}
      {error && <p className="mal" role="alert">{error}</p>}
    </section>
  );
}

export default function Entrenamiento() {
  const { usuario, cargando, abrir } = useSesion();
  const { id } = useParams();
  const ir = useNavigate();
  const [lista, setLista] = useState<Lista | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filtro, setFiltro] = useState<"todas" | "por revisar">("todas");
  const cargar = useCallback(() => {
    obtener<Lista>("/entrenamiento/fotos").then(setLista).catch((e) => setError((e as Error).message));
  }, []);
  useEffect(() => { if (usuario) cargar(); }, [usuario, cargar, id]);

  if (cargando) return <p className="muted">Cargando…</p>;
  if (!usuario) {
    return (
      <>
        <Titulo titulo="Fotos de entrenamiento">Las fotos con las que el modelo aprende a separar el cielo del resto.</Titulo>
        <section className="glass card">
          <p>Cada foto está dividida en cuadritos de 32 × 32 píxeles marcados como «cielo» o «no es cielo». El sistema propone las marcas y en esta pantalla se corrigen. Son las respuestas correctas con las que se entrena el modelo del paso 2 y con las que se mide qué tan bien funciona.</p>
          <p className="muted">Para ver, subir y marcar fotos hay que iniciar sesión.</p>
          <button className="btn primary" onClick={abrir}>Entrar</button>
        </section>
      </>
    );
  }
  const fotos = lista?.fotos ?? [];
  const siguiente = () => {
    const pendiente = porRevisar(fotos).find((f) => String(f.id) !== id);
    ir(pendiente ? `/entrenamiento/${pendiente.id}` : "/entrenamiento");
  };
  if (id) {
    return (
      <>
        <p><Link to="/entrenamiento">← Todas las fotos</Link></p>
        <Etiquetador key={id} id={Number(id)} siguiente={siguiente} borrada={() => ir("/entrenamiento")} />
      </>
    );
  }
  const r = lista?.resumen;
  const visibles = filtro === "todas" ? fotos : porRevisar(fotos);
  return (
    <>
      <Titulo titulo="Fotos de entrenamiento">
        Cada foto está dividida en cuadritos de 32 px marcados como «cielo» o «no es cielo»: son las respuestas
        correctas con las que aprende y se mide el modelo que separa el cielo.
      </Titulo>
      <Subir subida={(f) => ir(`/entrenamiento/${f.id}`)} />
      {error && <p className="mal" role="alert">{error}</p>}
      {r && (
        <section className="glass cifras" aria-label="Resumen del conjunto de datos">
          <div><strong>{r.total}</strong><span>fotos</span></div>
          <div><strong>{r.revisadas}</strong><span>revisadas por el equipo</span></div>
          <div><strong>{r.prueba}</strong><span>apartadas para la prueba</span></div>
          <div><strong>{Object.keys(r.escenas).length}</strong><span>tipos de foto</span></div>
        </section>
      )}
      {r && (
        <p className="pista">Por tipo: {Object.entries(r.escenas).map(([k, v]) => `${ESCENAS[k] ?? k}: ${v}`).join(" · ")}. Las fotos del mismo autor (o de la misma noche, si son del equipo) van siempre al mismo conjunto: así las de prueba son de verdad nuevas para el modelo.</p>
      )}
      <div className="fila-botones">
        <button className="btn chico" aria-pressed={filtro === "todas"} onClick={() => setFiltro("todas")}>Todas</button>
        <button className="btn chico" aria-pressed={filtro === "por revisar"} onClick={() => setFiltro("por revisar")}>Por revisar (primero las de prueba)</button>
      </div>
      <ul className="galeria">
        {visibles.map((f) => (
          <li key={f.id}>
            <Link to={`/entrenamiento/${f.id}`} className="glass">
              <img src={f.imagen} alt={`Foto ${f.id}: ${ESCENAS[f.escena] ?? f.escena}`} loading="lazy" />
              <span className="pista">{ESCENAS[f.escena] ?? f.escena} · {f.conjunto}</span>
              <span className={`chip ${f.revisada_por ? "ok" : ""}`}>{f.revisada_por ? "revisada" : "por revisar"}</span>
            </Link>
          </li>
        ))}
      </ul>
      {lista && !visibles.length && <p className="pista">No hay fotos {filtro === "por revisar" ? "por revisar" : "todavía"}.</p>}
    </>
  );
}
