"""Comandos: python -m sothix.cli {ingest,seed,candidatos,usuario-demo,rubin,precargar-cielo}"""
import argparse

from sothix.core.db import session
from sothix.services.ingest import ingest
from sothix.setup.seed import seed_catalogs

CLASES_RECORTES = ("bogus", "asteroid", "AGN", "SN", "VS")
CLASES_CURVAS = ("AGN", "QSO", "SNIa", "SNII", "RRL", "LPV", "E", "DSCT", "CEP", "Periodic-Other")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed")
    i = sub.add_parser("ingest")
    i.add_argument("--por-clase", type=int, default=100)
    i.add_argument("--por-clase-lc", type=int, default=50)
    i.add_argument("--falsos", type=int, default=0)
    i.add_argument("--solo-falsos", action="store_true")
    i.add_argument("--solo-curvas", action="store_true")
    sub.add_parser("candidatos")
    sub.add_parser("usuario-demo")
    r = sub.add_parser("rubin", help="Alertas públicas de Rubin (LSST) vía ALeRCE")
    r.add_argument("--falsos", type=int, default=220)
    r.add_argument("--reales", type=int, default=220)
    r.add_argument("--asteroides", type=int, default=80)
    r.add_argument("--por-clase", type=int, default=30, help="AGN, SN y VS con curva (20 a 400 detecciones)")
    pc = sub.add_parser("precargar-cielo", help="Descarga una vez la imagen del cielo de cada candidato (caché local)")
    pc.add_argument("--limite", type=int, default=None, help="como máximo N descargas nuevas")
    a = ap.parse_args()
    if a.cmd == "precargar-cielo":
        precargar_cielo(a.limite)
        return
    with session() as s:
        if a.cmd == "rubin":
            from sothix.services import rubin
            clases = {"asteroid": a.asteroides} | {k: a.por_clase for k in ("AGN", "SN", "VS")}
            print(f"objetos nuevos de Rubin: {rubin.ingest(s, a.falsos, a.reales, clases)}")
        elif a.cmd == "usuario-demo":
            from sothix.core.config import get_settings
            from sothix.core.seguridad import crear_o_actualizar
            st = get_settings()
            if not st.demo_password:
                raise SystemExit("Define DEMO_PASSWORD en .env (make env)")
            crear_o_actualizar(s, st.demo_user, "Cuenta de demostración", st.demo_password)
            print(f"usuario {st.demo_user} listo (contraseña en .env)")
        elif a.cmd == "candidatos":
            from sothix.models import Observatory
            from sothix.services.pipeline import crear_plan, generar_candidatos
            print(generar_candidatos(s))
            for o in s.query(Observatory).all():
                print(o.name, crear_plan(s, o.id))
        elif a.cmd == "seed":
            seed_catalogs(s)
            print("catálogos listos")
        else:
            rec = {} if (a.solo_falsos or a.solo_curvas) else {k: a.por_clase for k in CLASES_RECORTES}
            lc = {} if a.solo_falsos else {k: a.por_clase_lc for k in CLASES_CURVAS}
            n = ingest(rec, lc, s, a.falsos, 150 if a.solo_falsos else 0)
            print(f"objetos nuevos: {n}")


def precargar_cielo(limite: int | None = None) -> dict:
    """Con internet una sola vez: baja la imagen de SkyView de cada candidato a datos/cielo_cache.
    Usa la MISMA clave que /api/v1/cielo/imagen (ra y dec a 4 decimales, campo de 0.1°), así después la
    página la encuentra sin red. cielo.imagen respeta la pausa de 1 s entre consultas a SkyView."""
    from sqlalchemy import select

    from sothix.models import AstroObject, Candidate
    from sothix.services import cielo
    with session() as s:  # mismo orden que el mapa (/cielo): primero los de mayor prioridad
        filas = s.execute(select(AstroObject.ra_deg, AstroObject.dec_deg)
                          .join(Candidate, Candidate.object_id == AstroObject.id)
                          .where(Candidate.status != "descartado").order_by(Candidate.priority.desc())).all()
    vistos: set[str] = set()
    cuenta = dict(candidatos=0, ya_estaban=0, descargadas=0, fallidas=0)
    seguidas = 0
    for ra, dec in filas:
        f = cielo.clave_api(ra, dec)
        if f.name in vistos:
            continue
        vistos.add(f.name)
        cuenta["candidatos"] += 1
        if f.exists():
            cuenta["ya_estaban"] += 1
            continue
        if limite is not None and cuenta["descargadas"] + cuenta["fallidas"] >= limite:
            continue
        try:
            cielo.imagen(round(ra, 4), round(dec, 4), round(0.1, 3))
            cuenta["descargadas"] += 1
            seguidas = 0
            print(f"  ✓ {f.name}", flush=True)
        except cielo.SinImagen as e:
            cuenta["fallidas"] += 1
            seguidas += 1
            print(f"  ✗ {f.name}: {e}", flush=True)
            if seguidas >= 5:  # SkyView no responde: no tiene caso seguir insistiendo
                print("SkyView no responde; se detiene la precarga (lo ya bajado queda guardado).")
                break
    print(f"precarga del cielo: {cuenta}")
    return cuenta


if __name__ == "__main__":
    main()
