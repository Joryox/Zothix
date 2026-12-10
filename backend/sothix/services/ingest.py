"""Parte A · Ingesta: consulta ALeRCE (ZTF), guarda objetos, detecciones, recortes y clases del broker.

Es repetible: los objetos que ya existen se omiten. Respeta límites: pocos hilos y pausa entre peticiones.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from sothix.core.config import get_settings
from sothix.core.eventos import registrar
from sothix.models import (
    AstroObject,
    BrokerClassification,
    ClassLabel,
    Detection,
    IngestRun,
    Stamp,
)
from sothix.setup.seed import seed_catalogs

KINDS = ("science", "template", "difference")


class Alerce:
    def __init__(self, eventos: bool = True, base: str | None = None, etiqueta: str = "ALeRCE") -> None:
        self.eventos = eventos
        st = get_settings()
        self.st = st
        self.base = base or st.alerce_base_url
        self.etiqueta = etiqueta
        self.http = httpx.Client(
            headers={"User-Agent": st.alerce_user_agent}, timeout=60, follow_redirects=True)

    def get(self, path: str, params=None):
        for intento in range(7):
            time.sleep(self.st.alerce_pause_seconds)
            t0 = time.monotonic()
            try:
                r = self.http.get(f"{self.base}{path}", params=params)
                ms = round((time.monotonic() - t0) * 1000)
                if self.eventos:
                    registrar("peticion", f"{self.etiqueta} {path} → {r.status_code}",
                              {"ruta": path, "estado": r.status_code, "ms": ms, "fuente": self.etiqueta})
                if r.status_code == 429 or r.status_code >= 500:
                    espera = min(90, 3 * 2 ** intento)  # espera creciente si el servicio pide calma
                    if self.eventos:
                        registrar("espera", f"{self.etiqueta} pidió calma ({r.status_code}): espero {espera} s", {"segundos": espera, "estado": r.status_code})
                    time.sleep(espera)
                    continue
                r.raise_for_status()
                return r.json()
            except httpx.TransportError as e:
                if self.eventos:
                    registrar("error", f"{self.etiqueta} no responde: {type(e).__name__}", {"ruta": path})
                time.sleep(2 ** intento)
        raise RuntimeError(f"{self.etiqueta} no respondió: {path}")

    def stamp(self, oid: str, candid: int, kind: str) -> bytes | None:
        for intento in range(3):
            time.sleep(self.st.alerce_pause_seconds)
            try:
                t0 = time.monotonic()
                r = self.http.get(self.st.alerce_stamp_url,
                                  params=dict(oid=oid, candid=candid, type=kind, format="fits"))
                if self.eventos:
                    registrar("peticion", f"ALeRCE recorte {kind} → {r.status_code}",
                              {"ruta": "get_stamp", "estado": r.status_code, "ms": round((time.monotonic() - t0) * 1000)})
                if r.status_code == 200:
                    return r.content
                if r.status_code == 404:
                    return None
            except httpx.TransportError:
                pass
            time.sleep(2 ** intento)
        return None

    def listar(self, classifier: str, clase: str, n: int, **filtros) -> list[dict]:
        """Objetos de una clase (probabilidad alta del clasificador del broker)."""
        out: list[dict] = []
        pagina = 1
        while len(out) < n:
            params = dict(classifier=classifier, class_name=clase, ranking=1,
                          probability=0.9, page=pagina, page_size=min(100, n),
                          order_by="lastmjd", order_mode="DESC")
            params.update(filtros)
            d = self.get("/objects/", params)
            items = d.get("items", [])
            out += items
            if not items:
                break
            pagina += 1
        return out[:n]

    def paquete(self, o: dict) -> dict:
        oid = o["oid"]
        dets = self.get(f"/objects/{oid}/detections")
        probs = self.get(f"/objects/{oid}/probabilities")
        dets = sorted(dets, key=lambda d: d["mjd"])
        if not dets:
            raise IndexError(f"{oid} sin detecciones publicadas")
        con_stamp = [d for d in dets if d.get("has_stamp")] or dets[:1]
        ref = con_stamp[0]
        stamps = {k: self.stamp(oid, ref["candid"], k) for k in KINDS}
        return dict(obj=o, dets=dets, probs=probs, ref=ref["candid"], stamps=stamps)


def id_clase(s: Session, taxonomy: str, name: str, cache: dict) -> int:
    k = (taxonomy, name)
    if k not in cache:
        c = s.scalar(select(ClassLabel).where(
            ClassLabel.taxonomy == taxonomy, ClassLabel.name == name))
        if c is None:
            c = ClassLabel(taxonomy=taxonomy, name=name)
            s.add(c)
            s.flush()
        cache[k] = c.id
    return cache[k]


def guardar(s: Session, p: dict, cache: dict) -> bool:
    o = p["obj"]
    if s.scalar(select(AstroObject.id).where(AstroObject.oid == o["oid"])):
        return False
    ao = AstroObject(oid=o["oid"], survey_id=1, ra_deg=o["meanra"] % 360, dec_deg=o["meandec"],
                     first_mjd=o["firstmjd"], last_mjd=o["lastmjd"], n_det=len(p["dets"]))
    s.add(ao)
    s.flush()
    ref_det = None
    for d in p["dets"]:
        det = Detection(object_id=ao.id, candid=int(d["candid"]), band_id=int(d["fid"]),
                        mjd=d["mjd"], mag=d.get("magpsf"), mag_err=d.get("sigmapsf"),
                        broker_rb=d.get("rb"), is_diff_positive=d.get("isdiffpos", 1) == 1)
        s.add(det)
        if int(d["candid"]) == int(p["ref"]):
            ref_det = det
    s.flush()
    if ref_det is not None and all(p["stamps"].values()):  # recortes solo si están completos
        for kind, blob in p["stamps"].items():
            s.add(Stamp(detection_id=ref_det.id, kind=kind, fits_gz=blob))
    vistos = set()
    for pr in p["probs"]:
        clave = (pr["classifier_name"], pr["class_name"])
        if clave in vistos:
            continue
        vistos.add(clave)
        tax = ("stamp_classifier" if pr["classifier_name"].startswith("stamp")
               else "lc_classifier" if pr["classifier_name"].startswith("lc_classifier")
               else pr["classifier_name"][:40])
        s.add(BrokerClassification(
            object_id=ao.id, classifier=pr["classifier_name"],
            class_id=id_clase(s, tax, pr["class_name"], cache),
            probability=pr["probability"], ranking=pr["ranking"]))
    return True


def muestra_recortes(api: Alerce, cuotas: dict[str, int], max_listar: int, ahora_mjd: float) -> list[dict]:
    """Objetos recientes cuya clase (clasificador de recortes del broker, p >= 0.9) llena las cuotas."""
    vistos: list[dict] = []
    pagina = 1
    while len(vistos) < max_listar:
        d = api.get("/objects/", dict(page=pagina, page_size=100, order_by="lastmjd",
                                      order_mode="DESC", firstmjd=[ahora_mjd - 45, ahora_mjd + 1]))
        vistos += d.get("items", [])
        if not d.get("items"):
            break
        pagina += 1

    def clase(o: dict):
        try:
            for pr in api.get(f"/objects/{o['oid']}/probabilities"):
                if (pr["classifier_name"] == "stamp_classifier" and pr["ranking"] == 1
                        and pr["probability"] >= 0.9):
                    return o, pr["class_name"]
        except RuntimeError:
            pass
        return o, None

    cubos: dict[str, list[dict]] = {c: [] for c in cuotas}
    with ThreadPoolExecutor(get_settings().alerce_max_concurrency) as ex:
        for o, c in ex.map(clase, vistos):
            if c in cubos and len(cubos[c]) < cuotas[c]:
                cubos[c].append(o)
    print("[ingesta] recortes por clase:", {c: len(v) for c, v in cubos.items()}, flush=True)
    return [o for v in cubos.values() for o in v]


def muestra_falsos(api: Alerce, n: int, ahora_mjd: float, rb_max: float = 0.25) -> list[dict]:
    """Etiqueta débil de «falso»: objeto reciente con UNA sola detección y puntaje real/falso (rb) bajo."""
    cand: list[dict] = []
    pagina = 1
    while len(cand) < 1800:
        d = api.get("/objects/", dict(page=pagina, page_size=100, order_by="lastmjd", order_mode="DESC",
                                      firstmjd=[ahora_mjd - 30, ahora_mjd + 1], ndet=[1, 1]))
        cand += d.get("items", [])
        if not d.get("items"):
            break
        pagina += 1

    def rb(o: dict):
        try:
            dets = api.get(f"/objects/{o['oid']}/detections")
            return o, (dets[0].get("rb") if dets else None)
        except RuntimeError:
            return o, None

    out: list[dict] = []
    with ThreadPoolExecutor(get_settings().alerce_max_concurrency) as ex:
        for o, v in ex.map(rb, cand):
            if v is not None and v < rb_max and len(out) < n:
                out.append(o)
    print(f"[ingesta] falsos débiles: {len(out)} de {len(cand)} candidatos", flush=True)
    return out


def muestra_reales_recientes(api: Alerce, n: int, ahora_mjd: float) -> list[dict]:
    """Objetos recientes con 3 a 40 detecciones (persisten varias noches): contraparte «real» de la misma época."""
    out: list[dict] = []
    pagina = 1
    while len(out) < n:
        d = api.get("/objects/", dict(page=pagina, page_size=100, order_by="lastmjd", order_mode="DESC",
                                      firstmjd=[ahora_mjd - 30, ahora_mjd + 1], ndet=[3, 40]))
        out += d.get("items", [])
        if not d.get("items"):
            break
        pagina += 1
    return out[:n]


def muestra_curvas(api: Alerce, cuotas: dict[str, int], max_listar: int = 4200) -> list[dict]:
    """Objetos con 20 a 400 detecciones cuya clase más probable (lc_classifier, p >= 0.5) llena las cuotas.
    El filtro por clase del servicio no es fiable, así que se clasifica cada objeto por su cuenta."""
    vistos: list[dict] = []
    pagina = 1
    while len(vistos) < max_listar:
        d = api.get("/objects/", dict(page=pagina, page_size=100, order_by="lastmjd", order_mode="DESC", ndet=[20, 400]))
        vistos += d.get("items", [])
        if not d.get("items"):
            break
        pagina += 1

    def clase(o: dict):
        try:
            for pr in api.get(f"/objects/{o['oid']}/probabilities"):
                if pr["classifier_name"] == "lc_classifier" and pr["ranking"] == 1 and pr["probability"] >= 0.5:
                    return o, pr["class_name"]
        except RuntimeError:
            pass
        return o, None

    cubos: dict[str, list[dict]] = {c: [] for c in cuotas}
    with ThreadPoolExecutor(get_settings().alerce_max_concurrency) as ex:
        for o, c in ex.map(clase, vistos):
            if c in cubos and len(cubos[c]) < cuotas[c]:
                cubos[c].append(o)
    print("[ingesta] curvas por clase:", {c: len(v) for c, v in cubos.items()}, "de", len(vistos), flush=True)
    return [o for v in cubos.values() for o in v]


def ingest(cuotas_recortes: dict[str, int], clases_lc: dict[str, int], s: Session,
           n_falsos: int = 0, n_reales: int = 0) -> int:
    import datetime as dt
    seed_catalogs(s)
    run = IngestRun(params=dict(recortes=cuotas_recortes, curvas=clases_lc))
    s.add(run)
    s.flush()
    api = Alerce()
    cache: dict = {}
    nuevos = 0
    lotes: list[tuple[str, list[dict]]] = []
    if cuotas_recortes:
        ahora = dt.datetime.now(dt.UTC).timestamp() / 86400 + 40587
        lotes.append(("recortes", muestra_recortes(api, cuotas_recortes, 2600, ahora)))
    import datetime as dt2
    a2 = dt2.datetime.now(dt2.UTC).timestamp() / 86400 + 40587
    if n_falsos:
        lotes.append(("falsos", muestra_falsos(api, n_falsos, a2)))
    if n_reales:
        lotes.append(("reales recientes", muestra_reales_recientes(api, n_reales, a2)))
    if clases_lc:
        lotes.append(("curvas", muestra_curvas(api, clases_lc)))
    for nombre, objs in lotes:
        with ThreadPoolExecutor(get_settings().alerce_max_concurrency) as ex:
            for p in ex.map(api.paquete, objs):
                if guardar(s, p, cache):
                    nuevos += 1
        s.commit()
        print(f"[ingesta] {nombre}: {len(objs)} objetos, acumulado nuevos {nuevos}", flush=True)
    run.n_objects = nuevos
    run.finished_at = dt.datetime.now(dt2.UTC)
    return nuevos
