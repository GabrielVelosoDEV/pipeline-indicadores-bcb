"""Testes de qualidade de dados executados a cada carga."""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from datetime import date

from .config import SERIES


@dataclass
class Checagem:
    serie: str
    teste: str
    ok: bool
    detalhe: str


def checar(con: sqlite3.Connection, hoje: date | None = None) -> list[Checagem]:
    hoje = hoje or date.today()
    res: list[Checagem] = []
    for s in SERIES:
        n, ultima, fora = con.execute(
            """SELECT COUNT(*), MAX(data),
                      SUM(CASE WHEN valor NOT BETWEEN ? AND ? THEN 1 ELSE 0 END)
               FROM stg_observacoes WHERE codigo = ?""",
            (s.minimo, s.maximo, s.codigo)).fetchone()
        res.append(Checagem(s.nome, "tem_dados", n > 0, f"{n} observações"))
        if n == 0:
            continue
        res.append(Checagem(s.nome, "faixa_plausivel", (fora or 0) == 0,
                            f"{fora or 0} valores fora de [{s.minimo}, {s.maximo}]"))
        atraso = (hoje - date.fromisoformat(ultima)).days
        res.append(Checagem(s.nome, "atualizada", atraso <= s.defasagem_max_dias,
                            f"último dado em {ultima} ({atraso} dias; limite {s.defasagem_max_dias})"))
        if s.periodicidade == "mensal":
            # meses consecutivos sem buracos
            buracos = con.execute(
                """WITH m AS (SELECT mes, LAG(mes) OVER (ORDER BY mes) AS ant
                              FROM stg_observacoes WHERE codigo = ?)
                   SELECT COUNT(*) FROM m
                   WHERE ant IS NOT NULL AND date(mes || '-01', '-1 month') <> date(ant || '-01')""",
                (s.codigo,)).fetchone()[0]
            res.append(Checagem(s.nome, "sem_meses_faltando", buracos == 0, f"{buracos} lacunas"))
    return res


def resumo(checagens: list[Checagem]) -> dict:
    falhas = [c for c in checagens if not c.ok]
    return {"total": len(checagens), "falhas": len(falhas), "checagens": [asdict(c) for c in checagens]}
