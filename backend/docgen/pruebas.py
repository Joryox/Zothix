"""Ejecuta pytest y Vitest y guarda los resultados reales para la documentación."""
from __future__ import annotations

import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"


def correr() -> dict:
    GEN.mkdir(parents=True, exist_ok=True)
    junit = GEN / "pytest.xml"
    subprocess.run(["uv", "run", "--no-sync", "pytest", "-q", "../tests", f"--junitxml={junit}"], cwd=RAIZ / "backend", capture_output=True)
    vj = GEN / "vitest.json"
    subprocess.run(["npx", "vitest", "run", "--reporter=json", f"--outputFile={vj}"], cwd=RAIZ / "frontend", capture_output=True)
    casos, res = [], []
    t = ET.parse(junit).getroot()
    n = p = f = o = 0
    for c in t.iter("testcase"):
        est = "Falló" if c.find("failure") is not None or c.find("error") is not None else "Omitida" if c.find("skipped") is not None else "Pasó"
        n += 1; p += est == "Pasó"; f += est == "Falló"; o += est == "Omitida"
        casos.append([Path(c.get("classname", "").replace(".", "/")).name.replace("test_", "") or "pytest", c.get("name"), est])
    res.append(["Backend (pytest)", n, p, f, o])
    d = json.loads(vj.read_text())
    n2 = p2 = f2 = 0
    for tr in d["testResults"]:
        for a in tr["assertionResults"]:
            n2 += 1; ok = a["status"] == "passed"; p2 += ok; f2 += not ok
            casos.append(["interfaz", a["title"], "Pasó" if ok else "Falló"])
    res.append(["Frontend (Vitest)", n2, p2, f2, 0])
    out = dict(resumen=res, casos=casos)
    (GEN / "resultados_pruebas.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return out


if __name__ == "__main__":
    print(correr()["resumen"])
