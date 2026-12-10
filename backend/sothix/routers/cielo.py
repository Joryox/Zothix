"""Rutas del mapa del cielo: imagen real alrededor de una posición, el cielo de esta noche y los candidatos."""
from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from ninja import Query
from ninja.errors import HttpError
from sqlalchemy import select

from sothix.models import AstroObject, Candidate, Observatory, PlanItem
from sothix.routers.candidatos import SURVEYS
from sothix.services import cielo as srv_cielo  # alias: la ruta `cielo` taparía el módulo
from sothix.services import vocabulario as V
from sothix.utils.hilos import RouterEnHilos
from sothix_web.middleware import bd

router = RouterEnHilos()


@router.get("/cielo/imagen", tags=["mapa"])
def cielo_imagen(request: HttpRequest, ra: float = Query(..., ge=0, lt=360), dec: float = Query(..., ge=-90, le=90),
                 fov: float = Query(0.1, ge=0.02, le=2)):
    """Imagen real del cielo alrededor de una posición: caché local, SkyView (DSS2) si responde, y si no hay
    conexión, el recorte de ciencia guardado del objeto. La cabecera X-Fuente dice cuál se usó."""
    try:
        datos, fuente = srv_cielo.imagen_o_recorte(bd(request), round(ra, 4), round(dec, 4), round(fov, 3))
    except srv_cielo.SinImagen as e:
        raise HttpError(503, f"No hay imagen real disponible: {e}") from e
    return HttpResponse(datos, content_type="image/jpeg", headers={
        "Cache-Control": "max-age=86400" if fuente != "recorte" else "no-store",
        "X-Credito": srv_cielo.CREDITO.encode("ascii", "ignore").decode(), "X-Fuente": fuente,
        "X-Desde-Cache": str(fuente == "cache")})


@router.get("/cielo/noche", tags=["mapa"])
def cielo_noche(request: HttpRequest, observatorio_id: int | None = None, lat: float | None = Query(None, ge=-90, le=90),
                lon: float | None = Query(None, ge=-180, le=180), elev: float = Query(0, ge=-500, le=9000),
                ):
    """El cielo en este momento desde un observatorio o una ubicación: cenit, Luna y candidatos observables."""
    s = bd(request)
    if observatorio_id is not None:
        o = s.get(Observatory, observatorio_id)
        if o is None:
            raise HttpError(404, "Observatorio no encontrado")
        lat, lon, elev, nombre = o.lat_deg, o.lon_deg, o.elevation_m, o.name
    elif lat is not None and lon is not None:
        nombre = "Tu ubicación"
    else:
        raise HttpError(422, "Indica un observatorio o una latitud y longitud")
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status != "descartado").order_by(Candidate.priority.desc()).limit(300)).all()
    puntos = [dict(id=c.id, oid=o2.oid, survey=SURVEYS.get(o2.survey_id), ra=o2.ra_deg, dec=o2.dec_deg,
                   prioridad=c.priority,
                   clase=V.clase(c.reasoning.get("clase_broker"))["es"]) for c, o2 in filas]
    return dict(srv_cielo.noche(lat, lon, elev, puntos), nombre=nombre)


@router.get("/cielo", tags=["mapa"])
def cielo(request: HttpRequest, limite: int = Query(300, ge=1, le=1000)):
    s = bd(request)
    en_plan = set(s.scalars(select(PlanItem.candidate_id)).all())
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status != "descartado").order_by(Candidate.priority.desc()).limit(limite)).all()
    return [dict(id=c.id, oid=o.oid, survey=SURVEYS.get(o.survey_id), ra=o.ra_deg, dec=o.dec_deg,
                 prioridad=c.priority, prioridad_frase=V.frase_prioridad(c.priority), clase=V.clase(c.reasoning.get("clase_broker"))["es"],
                 en_plan=c.id in en_plan) for c, o in filas]
