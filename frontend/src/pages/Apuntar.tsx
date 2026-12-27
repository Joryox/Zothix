import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link, useNavigate } from "react-router-dom";
import { obtener, type Lugar } from "../api";
import { ahoraConZona, aLocal, colorEstrella, deAltAz, deRaDec, fechaDeLaDireccion, separacion, type Catalogo, type CieloAhora, type V3 } from "../cielo";
import { dejarFoto } from "../foto";
import { useApi } from "../hooks";
import { acomodar, ajustarCon, conArticulo, describir, EN_LA_MIRA, focal, guiar, masCercano, objetosDelCielo, paraAjustar, SOL_CERCA, type Ajuste } from "../mira";
import { angulos, corregir, proyectar, useSensores, type Marco } from "../sensores";

const ESPERA_BRUJULA = 3000;   // milisegundos: si en ese tiempo no llega nada, el aparato no tiene brújula
const CADA_MINUTO = 60000;     // el cielo gira un cuarto de grado por minuto
const CARDINALES: [number, string][] = [[0, "Norte"], [90, "Este"], [180, "Sur"], [270, "Oeste"]];

/** Sin cámara, el fondo es el mapa del cielo: las mismas estrellas y líneas del planetario, vistas como las vería la cámara. */
function Mapa({ marco, cielo, catalogo, ancho, alto, f }: { marco: Marco; cielo: CieloAhora; catalogo: Catalogo; ancho: number; alto: number; f: number }) {
  const lienzo = useRef<HTMLCanvasElement>(null);
  const estrellas = useMemo(() => new Map(catalogo.estrellas.map((e) => [e.hip, { e, v: aLocal(cielo.local_a_cielo, deRaDec(e.ra, e.dec)) }])), [cielo, catalogo]);
  useEffect(() => {
    const c = lienzo.current, ctx = c?.getContext("2d");
    if (!c || !ctx) return;
    const nitidez = Math.min(2, window.devicePixelRatio || 1);
    c.width = ancho * nitidez; c.height = alto * nitidez;   // cambiar el tamaño también borra lo anterior
    ctx.scale(nitidez, nitidez);
    const linea = (puntos: (V3 | undefined)[]) => {
      const [a, b] = puntos.map((v) => (v && v[2] >= 0 ? proyectar(marco, v, ancho, alto, f) : null));
      if (a && b) { ctx.moveTo(...a); ctx.lineTo(...b); }
    };
    ctx.strokeStyle = "rgba(108, 184, 240, .55)"; ctx.beginPath();
    for (const [, a, b] of catalogo.lineas) linea([estrellas.get(a)?.v, estrellas.get(b)?.v]);
    ctx.stroke();
    for (const { e, v } of estrellas.values()) {
      const p = v[2] >= 0 ? proyectar(marco, v, ancho, alto, f) : null;
      if (!p) continue;
      ctx.fillStyle = colorEstrella(e.color_bv);
      ctx.beginPath(); ctx.arc(p[0], p[1], Math.max(1.2, (4.2 - e.magnitud) * 0.9), 0, 7); ctx.fill();
    }
    ctx.strokeStyle = ctx.fillStyle = "#e9c46a"; ctx.beginPath();
    for (let az = 0; az < 360; az += 5) linea([deAltAz(0, az), deAltAz(0, az + 5)]);
    ctx.stroke();
    ctx.font = "600 14px Inter, sans-serif"; ctx.textAlign = "center";
    for (const [az, texto] of CARDINALES) { const p = proyectar(marco, deAltAz(0, az), ancho, alto, f); if (p) ctx.fillText(texto, p[0], p[1] + 18); }
  }, [marco, catalogo, estrellas, ancho, alto, f]);
  return <canvas ref={lienzo} aria-hidden="true" />;
}

/** «Apuntar»: la cámara a pantalla completa con el nombre de lo que hay en el cielo encima. */
export default function Apuntar() {
  const irA = useNavigate();
  const sens = useSensores();
  const lugares = useApi<Lugar[]>("/lugares");
  const catalogo = useApi<Catalogo>("/catalogo?magnitud=2.5");
  const [empezo, setEmpezo] = useState(false);
  const [camara, setCamara] = useState<"pidiendo" | "lista" | "sin">("pidiendo");
  const [medida, setMedida] = useState({ ancho: window.innerWidth, alto: window.innerHeight });
  const [cuadro, setCuadro] = useState<{ ancho: number; alto: number } | null>(null);   // el tamaño del video
  const [ciudad, setCiudad] = useState("");
  const [cielo, setCielo] = useState<CieloAhora | null>(null);
  const [sinRed, setSinRed] = useState(false);
  const [sinBrujula, setSinBrujula] = useState(false);
  const [ajuste, setAjuste] = useState<Ajuste | null>(null);   // dura mientras la pantalla siga abierta
  const [ajustando, setAjustando] = useState(false);
  const video = useRef<HTMLVideoElement>(null);
  const caja = useRef<HTMLDivElement>(null);
  const [fecha] = useState(fechaDeLaDireccion);

  const salir = () => ((window.history.state as { idx?: number } | null)?.idx ? irA(-1) : irA("/"));

  // La cámara se enciende después de tocar «Empezar» y se apaga al salir de la pantalla.
  useEffect(() => {
    if (!empezo) return;
    let vivo = true, flujo: MediaStream | null = null;
    const apagar = (f: MediaStream | null) => f?.getTracks().forEach((t) => t.stop());
    (async () => {
      try {
        const f = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: "environment", width: { ideal: 1920 }, height: { ideal: 1080 } } });
        if (!vivo || !video.current) return apagar(f);   // se salió antes de contestar
        flujo = f;
        video.current.srcObject = f;
        await video.current.play();
        if (vivo) setCamara("lista");
      } catch { if (vivo) setCamara("sin"); }
    })();
    return () => { vivo = false; apagar(flujo); };
  }, [empezo]);

  useEffect(() => {
    const medir = () => { const c = caja.current; if (c?.clientWidth) setMedida({ ancho: c.clientWidth, alto: c.clientHeight }); };
    medir();
    caja.current?.focus();
    window.addEventListener("resize", medir);
    return () => window.removeEventListener("resize", medir);
  }, []);

  const hayBrujula = !!sens.marco;
  useEffect(() => {
    if (!empezo || hayBrujula) { setSinBrujula(false); return; }
    const t = setTimeout(() => setSinBrujula(true), ESPERA_BRUJULA);
    return () => clearTimeout(t);
  }, [empezo, hayBrujula]);

  const elegida = lugares.datos?.find((l) => l.id === ciudad);
  const lat = sens.lat ?? elegida?.lat, lon = sens.lon ?? elegida?.lon;
  useEffect(() => {
    if (lat == null || lon == null) return;
    let vivo = true;
    const pedir = () => obtener<CieloAhora>(`/cielo?lat=${lat}&lon=${lon}${fecha ? `&fecha=${fecha}` : ""}`)
      .then((c) => { if (vivo) { setCielo(c); setSinRed(false); } }).catch(() => { if (vivo) setSinRed(true); });
    void pedir();
    const reloj = setInterval(pedir, CADA_MINUTO);
    return () => { vivo = false; clearInterval(reloj); };
  }, [lat, lon, fecha]);

  // De la brújula al norte verdadero, y de ahí a lo que se corrigió con «Ajustar».
  const deBrujula = useMemo(() => (sens.marco ? corregir(sens.marco, cielo?.declinacion ?? 0) : null), [sens.marco, cielo?.declinacion]);
  const marco = useMemo(() => deBrujula && corregir(deBrujula, ajuste?.rumbo ?? 0, ajuste?.altura ?? 0), [deBrujula, ajuste]);
  const objetos = useMemo(() => (cielo ? objetosDelCielo(cielo, catalogo.datos) : []), [cielo, catalogo.datos]);
  const { ancho, alto } = medida;
  const f = focal(ancho, alto, cuadro?.ancho || ancho, cuadro?.alto || alto);
  const deDia = cielo?.fase_clave === "dia";
  const cerca = marco && masCercano(marco, objetos);
  const enLaMira = cerca && cerca.lejos <= EN_LA_MIRA ? cerca.o : null;
  const sol = objetos.find((o) => o.clase === "sun");
  const haciaElSol = !!(marco && sol && separacion(marco.adelante, sol.v) <= SOL_CERCA);
  const guia = marco && !enLaMira ? guiar(marco, objetos, deDia) : null;
  const opciones = ajustando && marco && deBrujula ? paraAjustar(marco, objetos, deDia) : [];

  /** La imagen, la dirección, la hora y el lugar del mismo instante. «Analizar» los manda al servidor, que confirma qué se vio.
   *  De lo que se corrigió a mano va solo el rumbo: la altura es la que midió el celular, porque con ella el servidor
   *  comprueba si esa luz de veras es la Luna. */
  const tomar = () => {
    const v = video.current, lienzo = document.createElement("canvas");
    if (!v?.videoWidth) return;
    const lectura = { rumbo: null, altura: null, giro: null, ...(deBrujula && angulos(corregir(deBrujula, ajuste?.rumbo ?? 0))), lat: lat ?? null, lon: lon ?? null, momento: fecha ?? ahoraConZona() };
    lienzo.width = v.videoWidth; lienzo.height = v.videoHeight;
    lienzo.getContext("2d")?.drawImage(v, 0, 0);
    lienzo.toBlob((b) => {
      if (!b) return;
      dejarFoto({ archivo: new File([b], "apuntar.jpg", { type: "image/jpeg" }), lectura });
      irA("/analizar");
    }, "image/jpeg", 0.92);
  };

  return createPortal(
    <div ref={caja} tabIndex={-1} className="apuntar" role="dialog" aria-modal="true" aria-label="Apuntar al cielo" onKeyDown={(e) => { if (e.key === "Escape") salir(); }}>
      <video ref={video} playsInline muted aria-hidden="true"
        onLoadedMetadata={(e) => setCuadro({ ancho: e.currentTarget.videoWidth, alto: e.currentTarget.videoHeight })}
        onResize={(e) => setCuadro({ ancho: e.currentTarget.videoWidth, alto: e.currentTarget.videoHeight })} />
      {empezo && camara !== "lista" && marco && cielo && catalogo.datos && <Mapa marco={marco} cielo={cielo} catalogo={catalogo.datos} ancho={ancho} alto={alto} f={f} />}
      {marco && (
        <svg width={ancho} height={alto} aria-hidden="true">
          <circle className="mira" cx={ancho / 2} cy={alto / 2} r={26} />
          {acomodar(objetos, marco, ancho, alto, f).map(({ o, x, y, radio, nombre }) => (
            <g key={o.nombre} className={`${o.clase} ${o === enLaMira ? "elegido" : ""}`}>
              <circle cx={x} cy={y} r={radio} />
              {nombre && <text x={nombre.x} y={y + 5} textAnchor={nombre.ancla}>{o.nombre}</text>}
            </g>
          ))}
        </svg>
      )}

      <header>
        <button className="btn cerrar" onClick={salir} aria-label="Cerrar">✕</button>
        {marco && cielo && <span>{ajuste ? `Ajustado con ${ajuste.con}` : "Según tu brújula"}</span>}
      </header>
      {haciaElSol && <p className="sol" role="alert">Ahí está el Sol. No lo mires directo.</p>}

      <section className="ficha">
        {!empezo ? (
          <>
            <h1>Apuntar al cielo</h1>
            <p>Voy a usar tu cámara, tu brújula y tu ubicación. El video no sale de tu celular.</p>
            {/* El permiso de la brújula se pide en el toque mismo; después, el de la ubicación y el de la cámara. */}
            <button className="btn primary" onClick={() => void sens.activar().then(() => setEmpezo(true))}>Empezar</button>
          </>
        ) : ajustando ? (
          <>
            <p>{opciones.length ? "Pon en el círculo algo que estés viendo y toca su nombre:" : "A esa altura no hay nada brillante. Pon en el círculo la Luna o una estrella que veas."}</p>
            <div className="fila-botones">
              {opciones.map((o) => <button key={o.nombre} className="btn" onClick={() => { if (deBrujula) setAjuste(ajustarCon(deBrujula, o)); setAjustando(false); }}>{o.nombre}</button>)}
              {ajuste && <button className="btn" onClick={() => { setAjuste(null); setAjustando(false); }}>Quitar ajuste</button>}
              <button className="btn" onClick={() => setAjustando(false)}>Cancelar</button>
            </div>
          </>
        ) : (
          <>
            <div aria-live="polite">
              {!marco ? (
                sinBrujula ? <p>No encontré la brújula de este aparato, así que no sé hacia dónde apuntas. Puedes <Link to="/analizar">subir una foto</Link>.</p> : <p>Buscando la brújula…</p>
              ) : lat == null && !sens.error ? <p>Buscando tu ubicación…</p> : lat == null ? (
                <label className="campo">¿Desde dónde miras?
                  <select value={ciudad} onChange={(e) => setCiudad(e.target.value)}>
                    <option value="">Elige tu ciudad</option>
                    {lugares.datos?.map((l) => <option key={l.id} value={l.id}>{l.nombre}, {l.estado}</option>)}
                  </select>
                </label>
              ) : !cielo ? <p>{sinRed ? "No me pude conectar. Revisa tu internet." : "Calculando el cielo…"}</p>
                : enLaMira ? <><h2>{enLaMira.nombre}</h2><p>{describir(enLaMira, deDia)}</p></>
                  : guia ? (
                    <p className="guia">
                      <svg viewBox="0 0 24 24" aria-hidden="true" style={{ transform: `rotate(${Math.round(guia.flecha)}deg)` }}><path d="M4 12h15M13 5l7 7-7 7" /></svg>
                      {guia.texto}: ahí está {conArticulo(guia.o.nombre)}.
                    </p>
                  )
                    : <p>{deDia ? "De día no se ven las estrellas. Vuelve cuando oscurezca." : "Sube el celular hacia el cielo."}</p>}
            </div>
            {sens.error && !marco && <p className="pista">{sens.error}</p>}
            {camara === "sin" && <p className="pista">No pude usar la cámara{marco && cielo ? ": este es el mapa del cielo" : ""}.</p>}
            <div className="fila-botones">
              {marco && cielo && <button className="btn" onClick={() => setAjustando(true)}>¿No coincide? Ajustar</button>}
              {camara === "lista" && <button className="btn primary" onClick={tomar}>Tomar foto</button>}
            </div>
            {camara === "lista" && !deDia && <p className="pista">¿Estrellas débiles? Usa el modo noche de tu cámara y <Link to="/analizar">sube la foto</Link>.</p>}
          </>
        )}
      </section>
    </div>, document.body);
}
