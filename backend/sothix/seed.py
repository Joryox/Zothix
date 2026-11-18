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
BANDS = [(1, "g", 480), (2, "r", 640), (3, "i", 780)]
OBSERVATORIOS = [
    dict(name="Observatorio Astronómico Nacional San Pedro Mártir (UNAM)",
         lat_deg=31.0444, lon_deg=-115.4667, elevation_m=2800.0, timezone="America/Tijuana",
         source_url="https://www.astrossp.unam.mx/misc/obstools/sitio/spm_site_tapiaetal07.pdf"),
    dict(name="Observatorio Astrofísico Guillermo Haro (INAOE, Cananea)",
         lat_deg=31.0528, lon_deg=-110.3847, elevation_m=2480.0, timezone="America/Hermosillo",
         source_url="https://astro.inaoep.mx/en/observatories/oagh"),
]


def seed_catalogs(s: Session) -> None:
    if s.get(Survey, SURVEY["id"]) is None:
        s.add(Survey(**SURVEY))
    for fid, name, wl in BANDS:
        if s.get(Band, fid) is None:
            s.add(Band(id=fid, name=name, wavelength_nm=wl))
    for o in OBSERVATORIOS:
        if s.scalar(select(Observatory).where(Observatory.name == o["name"])) is None:
            s.add(Observatory(**o))
    s.flush()
