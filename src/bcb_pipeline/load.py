"""Carga no SQLite: estado persistido em CSV versionado + upsert idempotente."""
from __future__ import annotations

import csv
import sqlite3
from datetime import date, datetime
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS raw_observacoes (
    codigo        INTEGER NOT NULL,
    data          TEXT    NOT NULL,   -- ISO yyyy-mm-dd
    valor         TEXT,               -- mantido como texto na camada raw
    carregado_em  TEXT    NOT NULL,
    PRIMARY KEY (codigo, data)
);
"""


def conectar(db: Path | str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(db)
    con.executescript(DDL)
    return con


def para_iso(data_br: str) -> str:
    """'25/11/2026' -> '2026-11-25'."""
    return datetime.strptime(data_br, "%d/%m/%Y").date().isoformat()


def upsert(con: sqlite3.Connection, registros: list[dict]) -> int:
    """Insere ou atualiza observações (revisões do BCB sobrescrevem o valor anterior)."""
    agora = datetime.now().isoformat(timespec="seconds")
    linhas = [(r["codigo"], para_iso(r["data"]), r["valor"], agora) for r in registros]
    con.executemany(
        """INSERT INTO raw_observacoes (codigo, data, valor, carregado_em) VALUES (?, ?, ?, ?)
           ON CONFLICT (codigo, data) DO UPDATE SET valor = excluded.valor,
                                                    carregado_em = excluded.carregado_em
           WHERE raw_observacoes.valor IS NOT excluded.valor""",
        linhas,
    )
    con.commit()
    return len(linhas)


def ultima_data(con: sqlite3.Connection, codigo: int) -> date | None:
    v = con.execute("SELECT MAX(data) FROM raw_observacoes WHERE codigo = ?", (codigo,)).fetchone()[0]
    return date.fromisoformat(v) if v else None


def importar_csv(con: sqlite3.Connection, arquivo: Path) -> int:
    if not arquivo.exists():
        return 0
    with arquivo.open(encoding="utf-8", newline="") as fh:
        linhas = [(int(r["codigo"]), r["data"], r["valor"], r["carregado_em"]) for r in csv.DictReader(fh)]
    con.executemany("INSERT OR REPLACE INTO raw_observacoes VALUES (?, ?, ?, ?)", linhas)
    con.commit()
    return len(linhas)


def exportar_csv(con: sqlite3.Connection, arquivo: Path) -> int:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    cur = con.execute("SELECT codigo, data, valor, carregado_em FROM raw_observacoes ORDER BY codigo, data")
    linhas = cur.fetchall()
    with arquivo.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["codigo", "data", "valor", "carregado_em"])
        w.writerows(linhas)
    return len(linhas)
