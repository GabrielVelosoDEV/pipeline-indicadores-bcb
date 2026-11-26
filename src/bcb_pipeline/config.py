"""Catálogo de séries do SGS (Sistema Gerenciador de Séries Temporais do BCB)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Serie:
    codigo: int
    nome: str
    descricao: str
    unidade: str
    periodicidade: str          # "diaria" ou "mensal"
    minimo: float               # faixa plausível, usada nos testes de qualidade
    maximo: float
    defasagem_max_dias: int     # quantos dias sem dado novo ainda é aceitável


SERIES: tuple[Serie, ...] = (
    Serie(432, "selic_meta", "Meta da taxa Selic definida pelo Copom", "% a.a.", "diaria", 1, 30, 10),
    Serie(1, "dolar_venda", "Dólar comercial (venda), PTAX livre", "R$/US$", "diaria", 1, 10, 10),
    Serie(433, "ipca_mensal", "IPCA, variação mensal", "%", "mensal", -2, 5, 75),
    Serie(13522, "ipca_12m", "IPCA acumulado em 12 meses", "%", "mensal", -3, 20, 75),
    Serie(189, "igpm_mensal", "IGP-M, variação mensal", "%", "mensal", -5, 10, 75),
    Serie(24369, "desocupacao", "Taxa de desocupação (PNAD Contínua)", "%", "mensal", 2, 20, 120),
    Serie(24364, "ibc_br", "IBC-Br, índice com ajuste sazonal (2002=100)", "índice", "mensal", 50, 200, 120),
)

DATA_INICIAL = date(2012, 1, 1)
JANELA_MAX_ANOS_DIARIA = 10      # limite imposto pela API do SGS para séries diárias

POR_CODIGO = {s.codigo: s for s in SERIES}
