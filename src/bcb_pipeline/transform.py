"""Transformações SQL: tabela de referência das séries + staging + marts."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from .config import SERIES

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def criar_ref_series(con: sqlite3.Connection) -> None:
    con.executescript("""
        DROP TABLE IF EXISTS ref_series;
        CREATE TABLE ref_series (
            codigo INTEGER PRIMARY KEY, nome TEXT, descricao TEXT,
            unidade TEXT, periodicidade TEXT);
    """)
    con.executemany("INSERT INTO ref_series VALUES (?, ?, ?, ?, ?)",
                    [(s.codigo, s.nome, s.descricao, s.unidade, s.periodicidade) for s in SERIES])


def transformar(con: sqlite3.Connection, sql_dir: Path = SQL_DIR) -> None:
    criar_ref_series(con)
    for arquivo in sorted(sql_dir.glob("*.sql")):
        con.executescript(arquivo.read_text(encoding="utf-8"))
    con.commit()
