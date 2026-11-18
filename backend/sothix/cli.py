"""Comandos: python -m sothix.cli {ingest,seed}"""
import argparse

from sothix.db import session
from sothix.ingest import ingest
from sothix.seed import seed_catalogs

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
    a = ap.parse_args()
    with session() as s:
        if a.cmd == "rubin":
            from sothix import rubin
            clases = {"asteroid": a.asteroides} | {k: a.por_clase for k in ("AGN", "SN", "VS")}
            print(f"objetos nuevos de Rubin: {rubin.ingest(s, a.falsos, a.reales, clases)}")
        elif a.cmd == "usuario-demo":
            from sothix.config import get_settings
            from sothix.seguridad import crear_o_actualizar
            st = get_settings()
            if not st.demo_password:
                raise SystemExit("Define DEMO_PASSWORD en .env (make env)")
            crear_o_actualizar(s, st.demo_user, "Cuenta de demostración", st.demo_password)
            print(f"usuario {st.demo_user} listo (contraseña en .env)")
        elif a.cmd == "candidatos":
            from sothix.models import Observatory
            from sothix.pipeline import crear_plan, generar_candidatos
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


if __name__ == "__main__":
    main()
