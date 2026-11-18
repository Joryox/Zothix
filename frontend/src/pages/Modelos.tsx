import type { Modelo } from "../api";
import { useApi } from "../hooks";
import { T } from "../textos";

const pct = (v: unknown) => (typeof v === "number" ? v.toFixed(3) : "—");

export default function Modelos() {
  const { datos, error } = useApi<Modelo[]>("/modelos");
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  return (
    <>
      <h1>{T.modelos.titulo}</h1>
      <p className="muted">{T.modelos.nota}</p>
      <section className="glass card" style={{ overflowX: "auto" }}>
        <table>
          <thead><tr><th>Modelo</th><th>Tarea</th><th>Tipo</th><th>Exactitud</th><th>F1</th><th>AUC</th></tr></thead>
          <tbody>{datos?.map((m) => (
            <tr key={m.id}><td className="mono">{m.nombre}</td><td>{m.tarea}</td><td>{m.linea_base ? T.modelos.base : T.modelos.principal}</td>
              <td>{pct(m.metricas.exactitud)}</td><td>{pct(m.metricas.f1 ?? m.metricas.f1_macro)}</td><td>{pct(m.metricas.auc_roc ?? m.metricas.auc)}</td></tr>
          ))}</tbody>
        </table>
      </section>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,420px),1fr))", marginTop: 20 }}>
        {["vision_gradcam", "curvas_matriz_confusion", "curvas_importancia", "vision_curva_aprendizaje"].map((f) => (
          <figure className="glass card" style={{ margin: 0 }} key={f}>
            <img src={`/api/v1/figuras/${f}.png`} alt={f.replaceAll("_", " ")} style={{ width: "100%", height: "auto", borderRadius: 8, background: "#fff" }} loading="lazy" />
          </figure>
        ))}
      </div>
    </>
  );
}
