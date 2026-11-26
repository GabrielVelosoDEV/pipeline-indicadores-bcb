"""Extração da API do SGS com janelas de datas, retentativas e modo incremental."""
from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from typing import Callable, Iterator

from .config import JANELA_MAX_ANOS_DIARIA, Serie

log = logging.getLogger(__name__)

URL = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
       "?formato=json&dataInicial={ini}&dataFinal={fim}")

Fetcher = Callable[[str], list[dict]]


def http_get_json(url: str, tentativas: int = 4, espera: float = 2.0) -> list[dict]:
    """GET com retentativa exponencial. Retorna lista vazia quando a janela não tem dados (404)."""
    req = urllib.request.Request(url, headers={"User-Agent": "pipeline-indicadores-bcb/1.0",
                                               "Accept": "application/json"})
    for i in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                corpo = resp.read().decode("utf-8")
                return json.loads(corpo) if corpo.strip() else []
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []
            if i == tentativas or e.code not in (429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError):
            if i == tentativas:
                raise
        log.warning("falha em %s (tentativa %d/%d), aguardando %.0fs", url, i, tentativas, espera)
        time.sleep(espera)
        espera *= 2
    return []


def janelas(inicio: date, fim: date, anos: int) -> Iterator[tuple[date, date]]:
    """Quebra o intervalo [inicio, fim] em janelas de no máximo `anos` anos."""
    atual = inicio
    while atual <= fim:
        try:
            limite = atual.replace(year=atual.year + anos) - timedelta(days=1)
        except ValueError:  # 29/02
            limite = atual.replace(year=atual.year + anos, day=28) - timedelta(days=1)
        yield atual, min(limite, fim)
        atual = min(limite, fim) + timedelta(days=1)


def extrair_serie(serie: Serie, inicio: date, fim: date, fetch: Fetcher = http_get_json) -> list[dict]:
    """Baixa a série entre `inicio` e `fim` e devolve registros brutos com o código da série."""
    anos = JANELA_MAX_ANOS_DIARIA if serie.periodicidade == "diaria" else 50
    registros: list[dict] = []
    for ini, fim_j in janelas(inicio, fim, anos):
        url = URL.format(codigo=serie.codigo, ini=ini.strftime("%d/%m/%Y"), fim=fim_j.strftime("%d/%m/%Y"))
        dados = fetch(url)
        log.info("%-12s %s a %s: %d registros", serie.nome, ini, fim_j, len(dados))
        registros.extend({"codigo": serie.codigo, "data": d["data"], "valor": d["valor"]} for d in dados)
    return registros
