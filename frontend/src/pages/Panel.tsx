import { useState } from "react";
import { Link } from "react-router-dom";
import type { Candidato, Resumen } from "../api";
import { Cielo } from "../components/Cielo";
import { Contador } from "../components/Contador";
import { Termino } from "../components/Termino";
import { ComoLeer, Materia, Tecnico } from "../components/ui";
import { VistaRapida } from "../components/VistaRapida";
import { useVivo } from "../components/Vivo";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function Panel() {
  const { ultimoCandidato } = useVivo();
  const v = ultimoCandidato?.id ?? 0;
  const r = useApi<Resumen>(`/resumen?v=${v}`);
  const c = useApi<Candidato[]>(`/candidatos?limite=40&v=${v}`);
  const nuevoId = Number(ultimoCandidato?.datos?.id ?? -1);
  const [vista, setVista] = useState<number | null>(null);
  if (r.error || c.error) return <p className="aviso" role="alert">{T.error}</p>;
  const kpis: [string, number | undefined, string][] = [
    ["Objetos analizados", r.datos?.objetos, "Puntos del cielo con alertas reales de ZTF y Rubin guardados en la base."],
    ["Mediciones de brillo", r.datos?.detecciones, "Cada vez que el telescopio midió a uno de esos objetos."],
    ["Candidatos por revisar", r.datos?.candidatos_pendientes, "Los que el agente recomienda mirar."],
    ["Descartados", r.datos?.descartados, "Defectos de cámara, asteroides u otros que el agente o una persona descartó."],
  ];
  return (
    <>
      <section className="glass hero">
        <Cielo />
        <h1>{T.panel.titulo}</h1>
        <p className="muted" style={{ maxWidth: 680 }}>{T.panel.sub}</p>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link className="btn primary" to="/como-piensa" style={{ textDecoration: "none" }}>Ver cómo piensa SothiX</Link>
          <Link className="btn" to="/mapa" style={{ textDecoration: "none" }}>Mapa del cielo</Link>
          <Link className="btn" to="/reto" style={{ textDecoration: "none" }}>Reto: ¿humano o IA?</Link>
        </div>
      </section>
      <section className="grid kpis" aria-label="Indicadores">
        {kpis.map(([l, v, d]) => (
          <div className="glass kpi" key={l} title={d}><div className="v">{v === undefined ? "—" : <Contador valor={v} />}</div><div className="l">{l}</div><div className="pista" style={{ marginTop: 6 }}>{d}</div></div>
        ))}
      </section>
      <div className="cabecera" style={{ margin: "32px 4px 6px" }}><h2>{T.panel.lista}</h2><span style={{ display: "flex", gap: 6 }}><Materia m="VCML" /><Materia m="IA" /></span></div>
      <ComoLeer titulo="Cómo leer esta lista">
        <ul>
          <li>El <strong>nombre</strong> (como ZTF18aabiuar) lo pone el telescopio <Termino t="ZTF" />: «ZTF», el año en que se vio por primera vez (18 = 2018) y un código de letras. Los de <Termino t="Rubin (Observatorio)">Rubin</Termino> son un número largo.</li>
          <li><strong>¿Es real?</strong> lo responde la red neuronal mirando las fotos <Materia m="VCML" />. <strong>Rareza</strong> mide qué tan diferente es su <Termino t="Curva de luz">curva de luz</Termino> <Materia m="VCML" />. La <strong>prioridad</strong> la decide el agente de IA combinando todo <Materia m="IA" />.</li>
        </ul>
      </ComoLeer>
      <div className="list">
        {c.datos?.length === 0 && <p className="muted">{T.panel.vacio}</p>}
        {c.datos?.map((x, i) => (
          <div key={x.id} className={`glass row ${x.id === nuevoId ? "nuevo-aparece" : ""}`}>
            <span className="rank">{String(i + 1).padStart(2, "0")}</span>
            <button className="fila-boton" onClick={() => setVista(x.id)} aria-haspopup="dialog" aria-label={`Vista rápida de ${x.oid}, ${x.clase.es}`}>
              <strong className="mono">{x.oid}</strong>{" "}
              {x.survey && <span className="chip survey" title={x.survey === "Rubin" ? "Alerta pública del Observatorio Vera C. Rubin" : "Alerta de Zwicky Transient Facility"}>{x.survey}</span>}{" "}
              <span className="chip" title={x.clase.que_es}>{x.clase.es}</span>
              {x.banderas.map((b) => <span key={b} className={`chip ${b}`}>{b}</span>)}
              <span className="muted" style={{ display: "block", fontSize: ".86rem", marginTop: 2 }}>
                {x.p_real_frase} · {x.anomalia == null || x.anomalia < 0 ? x.anomalia_frase : `Curva ${x.anomalia_frase.toLowerCase()}`} · {x.observaciones.toLocaleString("es-MX")} observaciones
              </span>
            </button>
            <span style={{ minWidth: 130 }}>
              <div style={{ fontSize: ".8rem" }}>Prioridad <strong>{x.prioridad_frase.toLowerCase()}</strong></div>
              <div className="bar" role="presentation"><i style={{ width: `${Math.min(100, x.prioridad * 100)}%` }} /></div>
              <Link to={`/candidato/${x.id}`} className="pista">Ficha completa →</Link>
            </span>
          </div>
        ))}
      </div>
      <VistaRapida id={vista} cerrar={() => setVista(null)} />
      <Tecnico titulo="Ver cómo se calculan estas escalas">
        <p className="pista">Probabilidad de ser real (red neuronal): ≥ 95 % «casi seguro que es real», ≥ 80 % «muy probablemente real», ≥ 60 % «probablemente real», ≥ 40 % «dudoso», ≥ 20 % «probablemente falso». Rareza (detector de anomalías, de 0 a 1): ≥ 0.8 «muy inusual», ≥ 0.6 «inusual», ≥ 0.4 «algo inusual». Prioridad (utilidad del agente, de 0 a 1): ≥ 0.5 alta, ≥ 0.3 media. Los umbrales están en el vocabulario del sistema.</p>
      </Tecnico>
    </>
  );
}
