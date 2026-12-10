"""Estado detallado del sistema (RF-35): Oracle, modelos, caché de imágenes, fuentes externas y última ingesta.

Responde la pregunta «¿y si se cae ALeRCE, el observatorio o el servidor?» con datos: qué tiene SothiX
en local para seguir funcionando y qué fuentes externas responden ahora. Es rápido a propósito: sin red
contesta en milisegundos, y con red las fuentes se consultan en paralelo con un plazo corto.
"""
from __future__ import annotations

import datetime as dt
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, wait

from sqlalchemy import func, select, text

from sothix.core import fuentes
from sothix.core.config import get_settings
from sothix.services import cielo

# Archivos que la inferencia necesita (vision_rubin_cnn.pt solo si el modelo elegido de Rubin es la red).
MODELOS_NECESARIOS = ("vision_cnn.pt", "curvas_rf_iso.joblib", "vision_rubin.joblib")
PLAZO_FUENTES_S = 1.5  # lo más que la página de salud espera a las fuentes externas


def _fuentes() -> dict[str, str]:
    st = get_settings()
    return {"alerce_ztf": st.alerce_base_url, "alerce_rubin": st.alerce_lsst_url,
            "skyview": cielo.SKYVIEW, "aladin": cielo.ALADIN_HIPS}


def estado_fuentes(plazo: float = PLAZO_FUENTES_S) -> dict[str, bool | None]:
    """Consulta todas las fuentes a la vez y espera a lo más `plazo` segundos.
    True = responde, False = no responde, None = no contestó a tiempo (se sigue comprobando de fondo)."""
    urls = _fuentes()
    if fuentes.sin_red():
        return dict.fromkeys(urls, False)
    ex = ThreadPoolExecutor(max_workers=len(urls))
    tareas = {nombre: ex.submit(fuentes.disponible, nombre, url) for nombre, url in urls.items()}
    wait(tareas.values(), timeout=plazo)
    ex.shutdown(wait=False)  # no esperar a las lentas: terminan solas y quedan en la memoria de fuentes.py
    return {n: (t.result() if t.done() else fuentes.conocido(n)) for n, t in tareas.items()}


def _modelos() -> dict:
    """Qué archivos de modelo hay. Los .pt de PyTorch son archivos zip: se revisa su índice (milisegundos)
    para detectar uno dañado ANTES de que falle una inferencia en plena demostración."""
    carpeta = get_settings().models_path
    presentes = sorted(p.name for p in carpeta.iterdir() if p.suffix in (".pt", ".joblib"))
    faltan = [m for m in MODELOS_NECESARIOS if m not in presentes]
    ilegibles = []
    for nombre in presentes:
        if nombre.endswith(".pt"):
            try:
                with zipfile.ZipFile(carpeta / nombre):
                    pass
            except (zipfile.BadZipFile, OSError):
                ilegibles.append(nombre)
    return {"ok": not faltan and not ilegibles, "presentes": presentes, "faltan": faltan, "ilegibles": ilegibles}


def _cache(s) -> dict:
    """¿Cuántos candidatos tienen ya su imagen del cielo guardada? (las mismas claves que /cielo/imagen)."""
    from sothix.models import AstroObject, Candidate
    archivos = {p.name for p in cielo.CACHE.glob("*.jpg")} if cielo.CACHE.exists() else set()
    pos = s.execute(select(AstroObject.ra_deg, AstroObject.dec_deg).join(Candidate, Candidate.object_id == AstroObject.id)
                    .where(Candidate.status != "descartado").distinct()).all()
    cubiertos = sum(cielo.clave_api(ra, dec).name in archivos for ra, dec in pos)
    return {"imagenes": len(archivos), "candidatos": len(pos), "candidatos_con_imagen": cubiertos,
            "cobertura": round(cubiertos / len(pos), 3) if pos else None}


def _iso(d: dt.datetime | None) -> str | None:
    if d is None:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=dt.UTC)).isoformat()


def _ultima_ingesta(s) -> str | None:
    """Lo más reciente entre las corridas de ingesta (ingest_run) y la bitácora de «En vivo» (system_event)."""
    from sothix.models import IngestRun, SystemEvent
    corrida = s.scalar(select(func.max(func.coalesce(IngestRun.finished_at, IngestRun.started_at))))
    vivo = s.scalar(select(func.max(SystemEvent.created_at))
                    .where(SystemEvent.kind.in_(("objeto_nuevo", "ingesta_fin"))))
    fechas = [(d if d.tzinfo else d.replace(tzinfo=dt.UTC)) for d in (corrida, vivo) if d is not None]
    return _iso(max(fechas)) if fechas else None


def detalle(s) -> dict:
    """Estado completo. `modo` es «en línea» solo si ALeRCE (la fuente que actualiza los datos) responde."""
    t0 = time.perf_counter()
    out: dict = {"sin_red": fuentes.sin_red(), "modelos": _modelos()}
    try:
        s.execute(text("select 1 from dual"))
        out["oracle"] = {"ok": True, "error": None}
    except Exception as e:  # noqa: BLE001  — informar, no tumbar la página
        out["oracle"] = {"ok": False, "error": type(e).__name__}
    if out["oracle"]["ok"]:
        out["cache"] = _cache(s)
        out["ultima_ingesta"] = _ultima_ingesta(s)
    else:
        out["cache"] = {"imagenes": len(list(cielo.CACHE.glob("*.jpg"))), "candidatos": None,
                        "candidatos_con_imagen": None, "cobertura": None}
        out["ultima_ingesta"] = None
    out["fuentes"] = estado_fuentes()
    f = out["fuentes"]
    # «Datos locales» cuando se SABE que ALeRCE no responde (o con SOTHIX_SIN_RED). Si aún no contestó
    # dentro del plazo (None), se presume en línea y la comprobación sigue de fondo para la próxima consulta.
    en_linea = not fuentes.sin_red() and any(f.get(k) is not False for k in ("alerce_ztf", "alerce_rubin"))
    out["comprobando"] = any(v is None for v in f.values())
    out["modo"] = "en línea" if en_linea else "datos locales"
    out["mensaje"] = ("Fuentes externas disponibles: los datos se pueden actualizar." if en_linea else
                      "Funcionando con datos locales: lo guardado en Oracle y la caché; las fuentes externas no responden.")
    out["medido_en"] = dt.datetime.now(dt.UTC).isoformat()
    out["ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return out
