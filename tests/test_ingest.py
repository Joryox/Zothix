"""La ingesta es idempotente y reintenta ante 429 (con servicio simulado, sin red)."""
import httpx

from sothix.core.db import session
from sothix.models import AstroObject
from sothix.services.ingest import Alerce, guardar


def paquete(oid="ZTFprueba00001"):
    dets = [dict(candid=9000000000000001 + k, fid=1, mjd=61000.0 + k, magpsf=18.0, sigmapsf=0.1, rb=0.9,
                 isdiffpos=1, has_stamp=True) for k in range(3)]
    obj = dict(oid=oid, meanra=10.0, meandec=20.0, firstmjd=61000.0, lastmjd=61002.0)
    return dict(obj=obj, dets=dets, probs=[dict(classifier_name="lc_classifier", class_name="AGN",
                probability=0.95, ranking=1)], ref=dets[0]["candid"], stamps={k: None for k in ("science", "template", "difference")})


def test_guardar_es_idempotente():
    with session() as s:
        s.query(AstroObject).filter(AstroObject.oid.like("ZTFprueba%")).delete()
        s.flush()
        from sothix.setup.seed import seed_catalogs
        seed_catalogs(s)
        assert guardar(s, paquete(), {}) is True
        assert guardar(s, paquete(), {}) is False  # repetido: se omite
        s.rollback()


def test_reintenta_ante_429(monkeypatch):
    llamadas = {"n": 0}

    def manejador(req):
        llamadas["n"] += 1
        return httpx.Response(429) if llamadas["n"] < 3 else httpx.Response(200, json={"ok": True})

    a = Alerce()
    a.http = httpx.Client(transport=httpx.MockTransport(manejador))
    a.st.alerce_pause_seconds = 0
    monkeypatch.setattr("time.sleep", lambda *_: None)
    assert a.get("/objects/") == {"ok": True} and llamadas["n"] == 3
