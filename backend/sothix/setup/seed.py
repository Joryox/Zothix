"""Catálogos fijos: survey, filtros y observatorios (con su fuente)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from sothix.models import Band, Observatory, Survey

SURVEY = dict(
    id=1, name="ZTF", broker="ALeRCE",
    license=("Datos públicos de Zwicky Transient Facility distribuidos por ALeRCE; "
             "ver términos en https://alerce.science y https://www.ztf.caltech.edu/ztf-public-releases.html"),
    url="https://api.alerce.online/ztf/v1",
)
RUBIN = dict(
    id=2, name="Rubin (LSST)", broker="ALeRCE",
    license=("Alertas públicas del Observatorio Vera C. Rubin distribuidas por ALeRCE. Según la política de datos de "
             "Rubin, cualquier persona en el mundo puede compartir, analizar y publicar con datos públicos, y las "
             "alertas llegan a los brokers sin periodo de embargo (https://prompt-products.lsst.io/access/index.html)."),
    url="https://api-lsst.alerce.online",
)
# (código, survey, nombre, longitud de onda efectiva en nm). Rubin: tabla de https://lsstcam.lsst.io/
BANDS = [(1, 1, "g", 480), (2, 1, "r", 640), (3, 1, "i", 780),
         (16, 2, "u", 372), (11, 2, "g", 481), (12, 2, "r", 622), (13, 2, "i", 756), (14, 2, "z", 868),
         (15, 2, "y", 975)]
# Código de banda de ALeRCE para Rubin (band_map: 1 g, 2 r, 3 i, 4 z, 5 y, 6 u) → código propio = 10 + código
RUBIN_BANDA_OFFSET = 10
OBSERVATORIOS = [
    dict(name="Observatorio Astronómico Nacional San Pedro Mártir (UNAM)",
         lat_deg=31.0444, lon_deg=-115.4667, elevation_m=2800.0, timezone="America/Tijuana",
         source_url="https://www.astrossp.unam.mx/misc/obstools/sitio/spm_site_tapiaetal07.pdf"),
    dict(name="Observatorio Astrofísico Guillermo Haro (INAOE, Cananea)",
         lat_deg=31.0528, lon_deg=-110.3847, elevation_m=2480.0, timezone="America/Hermosillo",
         source_url="https://astro.inaoep.mx/en/observatories/oagh"),
]


def seed_catalogs(s: Session) -> None:
    for sv in (SURVEY, RUBIN):
        if s.get(Survey, sv["id"]) is None:
            s.add(Survey(**sv))
    s.flush()
    for fid, sid, name, wl in BANDS:
        if s.get(Band, fid) is None:
            s.add(Band(id=fid, survey_id=sid, name=name, wavelength_nm=wl))
    for o in OBSERVATORIOS:
        if s.scalar(select(Observatory).where(Observatory.name == o["name"])) is None:
            s.add(Observatory(**o))
    s.flush()
