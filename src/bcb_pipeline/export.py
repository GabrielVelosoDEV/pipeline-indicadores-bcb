"""Exporta os marts para o dashboard estático (docs/data/*.json)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def _linhas(con: sqlite3.Connection, sql: str) -> list[dict]:
    cur = con.execute(sql)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def exportar(con: sqlite3.Connection, destino: Path, qualidade: dict) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    payload = {
        "atualizado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ultimos": _linhas(con, "SELECT * FROM mart_ultimos_valores ORDER BY codigo"),
        "mensal": _linhas(con, "SELECT * FROM mart_painel_derivado ORDER BY mes"),
        "qualidade": {k: v for k, v in qualidade.items() if k != "checagens"}
                     | {"falhas_detalhe": [c for c in qualidade["checagens"] if not c["ok"]]},
    }
    arquivo = destino / "indicadores.json"
    arquivo.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    (destino / "qualidade.json").write_text(json.dumps(qualidade, ensure_ascii=False, indent=1), encoding="utf-8")
    return arquivo
