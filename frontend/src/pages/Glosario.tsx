import { useState } from "react";
import type { Vocab } from "../api";
import { useApi } from "../hooks";
import { T } from "../textos";

export default function Glosario() {
  const { datos, error } = useApi<Vocab>("/vocabulario");
  const [q, setQ] = useState("");
  if (error) return <p className="aviso" role="alert">{T.error}</p>;
  if (!datos) return <p className="muted">{T.cargando}</p>;
  const f = (s: string) => s.toLowerCase().includes(q.toLowerCase());
  const terminos = datos.glosario.filter((g) => f(g.t) || f(g.d));
  const clases = Object.entries(datos.clases).filter(([k, c]) => f(k) || f(c.es) || f(c.que_es));
  return (
    <>
      <h1>Glosario</h1>
      <input type="search" placeholder="Buscar una palabra…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Buscar en el glosario" style={{ maxWidth: 420, marginBottom: 18 }} />
      <section className="glass card"><h2>Palabras</h2>
        <dl style={{ display: "grid", gap: 10, margin: 0 }}>{terminos.map((g) => <div key={g.t}><dt style={{ fontWeight: 600 }}>{g.t}</dt><dd style={{ margin: 0 }} className="muted">{g.d}</dd></div>)}</dl>
      </section>
      <section className="glass card" style={{ marginTop: 18 }}><h2>Tipos de objetos</h2>
        <table><thead><tr><th>Código</th><th>Nombre</th><th>Qué es</th></tr></thead>
          <tbody>{clases.map(([k, c]) => <tr key={k}><td className="mono">{k}</td><td>{c.es}</td><td>{c.que_es}</td></tr>)}</tbody></table>
      </section>
    </>
  );
}
