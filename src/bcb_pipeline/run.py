"""Orquestra o pipeline: extract -> load -> transform -> quality -> export.

Uso:
    python -m bcb_pipeline.run                 # incremental
    python -m bcb_pipeline.run --full-refresh  # recarrega tudo desde DATA_INICIAL
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

from . import extract, load, quality, transform
from .config import DATA_INICIAL, SERIES

ROOT = Path(__file__).resolve().parents[2]
ESTADO = ROOT / "data" / "warehouse" / "observacoes.csv"
DB = ROOT / "data" / "warehouse" / "indicadores.db"
DOCS_DATA = ROOT / "docs" / "data"

# reprocessa os últimos dias para capturar revisões publicadas pelo BCB
JANELA_REVISAO = timedelta(days=60)

log = logging.getLogger("pipeline")


def executar(full_refresh: bool = False, fetch=extract.http_get_json, hoje: date | None = None,
             estado: Path = ESTADO, db: Path = DB, docs: Path = DOCS_DATA) -> dict:
    hoje = hoje or date.today()
    db.unlink(missing_ok=True)
    con = load.conectar(db)
    try:
        if not full_refresh:
            log.info("estado anterior: %d observações", load.importar_csv(con, estado))
        for s in SERIES:
            ultima = load.ultima_data(con, s.codigo)
            inicio = DATA_INICIAL if ultima is None else max(DATA_INICIAL, min(ultima, hoje) - JANELA_REVISAO)
            registros = extract.extrair_serie(s, inicio, hoje, fetch=fetch)
            load.upsert(con, registros)
        transform.transformar(con)
        checagens = quality.checar(con, hoje)
        res = quality.resumo(checagens)
        for c in checagens:
            (log.info if c.ok else log.error)("[%s] %-12s %-20s %s", "OK " if c.ok else "FALHA",
                                               c.serie, c.teste, c.detalhe)
        load.exportar_csv(con, estado)
        from .export import exportar
        exportar(con, docs, res)
        log.info("qualidade: %d checagens, %d falhas", res["total"], res["falhas"])
        return res
    finally:
        con.close()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full-refresh", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    res = executar(full_refresh=args.full_refresh)
    return 1 if res["falhas"] else 0


if __name__ == "__main__":
    sys.exit(main())
