"""Extração da API do SGS com janelas de datas, retentativas, pausa entre chamadas e modo incremental."""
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

PAUSA_ENTRE_CHAMADAS = 1.5   # segundos; evita o limite de requisições da API


class RespostaInvalida(Exception):
    """A API respondeu 200, mas com um corpo que não é JSON (ex.: página de erro ou limite de requisições)."""


def http_get_json(url: str, tentativas: int = 5, espera: float = 3.0) -> list[dict]:
    """GET com retentativa exponencial.

    Trata como falha temporária: HTTP 429/5xx, erros de rede e respostas que não são JSON.
    Retorna lista vazia quando a janela não tem dados (404).
    """
    req = urllib.request.Request(url, headers={"User-Agent": "pipeline-indicadores-bcb/1.0",
                                               "Accept": "application/json"})
    for i in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                corpo = resp.read().decode("utf-8", errors="replace")
            if not corpo.strip():
                return []
            try:
                return json.loads(corpo)
            except json.JSONDecodeError as e:
                raise RespostaInvalida(corpo[:200].replace("\n", " ")) from e
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []
            if i == tentativas or e.code not in (429, 500, 502, 503, 504):
                raise
            motivo = f"HTTP {e.code}"
        except RespostaInvalida as e:
            if i == tentativas:
                raise
            motivo = f"resposta não-JSON: {e}"
        except (urllib.error.URLError, TimeoutError) as e:
            if i == tentativas:
                raise
            motivo = str(e)
        log.warning("tentativa %d/%d falhou (%s); nova tentativa em %.0fs", i, tentativas, motivo, espera)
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
        time.sleep(PAUSA_ENTRE_CHAMADAS if fetch is http_get_json else 0)
        log.info("%-12s %s a %s: %d registros", serie.nome, ini, fim_j, len(dados))
        registros.extend({"codigo": serie.codigo, "data": d["data"], "valor": d["valor"]} for d in dados)
    return registros
