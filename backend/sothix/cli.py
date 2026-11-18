"""Comandos: python -m sothix.cli {ingest,seed}"""
import argparse
from sothix.db import session
from sothix.ingest import ingest
from sothix.seed import seed_catalogs

CLASES_RECORTES = ("bogus", "asteroid", "AGN", "SN", "VS")
CLASES_CURVAS = ("AGN", "QSO", "SNIa", "SNII", "RRL", "LPV", "E", "DSCT", "CEP")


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
    a = ap.parse_args()
    with session() as s:
        if a.cmd == "seed":
            seed_catalogs(s)
            print("catálogos listos")
        else:
            rec = {} if (a.solo_falsos or a.solo_curvas) else {k: a.por_clase for k in CLASES_RECORTES}
            lc = {} if a.solo_falsos else {k: a.por_clase_lc for k in CLASES_CURVAS}
            n = ingest(rec, lc, s, a.falsos, 150 if a.solo_falsos else 0)
            print(f"objetos nuevos: {n}")


if __name__ == "__main__":
    main()
