import json
from datetime import date
from pathlib import Path

from bcb_pipeline import extract
from bcb_pipeline.config import POR_CODIGO
from bcb_pipeline.load import conectar, upsert


def test_janelas_respeitam_limite_de_10_anos():
    js = list(extract.janelas(date(2012, 1, 1), date(2026, 11, 25), 10))
    assert js[0] == (date(2012, 1, 1), date(2021, 12, 31))
    assert js[1] == (date(2022, 1, 1), date(2026, 11, 25))
    for ini, fim in js:
        assert fim.year - ini.year <= 10


def test_serie_diaria_faz_uma_chamada_por_janela(fake):
    extract.extrair_serie(POR_CODIGO[1], date(2012, 1, 1), date(2026, 11, 25), fetch=fake)
    assert len(fake.chamadas) == 2


def test_serie_mensal_faz_uma_chamada(fake):
    extract.extrair_serie(POR_CODIGO[433], date(2012, 1, 1), date(2026, 11, 25), fetch=fake)
    assert len(fake.chamadas) == 1


def test_formato_real_da_api_e_carregado():
    amostra = json.loads((Path(__file__).parent / "fixtures" / "sgs_1_amostra.json").read_text())
    regs = extract.extrair_serie(POR_CODIGO[1], date(2026, 11, 23), date(2026, 11, 25), fetch=lambda _: amostra)
    con = conectar()
    upsert(con, regs)
    assert con.execute("SELECT data, valor FROM raw_observacoes ORDER BY data").fetchall()[0] == ("2026-11-23", "5.9708")


def test_resposta_nao_json_e_tratada_como_falha_temporaria(monkeypatch):
    """A API às vezes responde 200 com HTML; o cliente deve tentar de novo."""
    respostas = iter([b"<html>Limite de requisicoes</html>", b'[{"data":"25/11/2026","valor":"5.8825"}]'])

    class Resp:
        def __init__(self, corpo): self.corpo = corpo
        def read(self): return self.corpo
        def __enter__(self): return self
        def __exit__(self, *a): return False

    monkeypatch.setattr(extract.urllib.request, "urlopen", lambda req, timeout: Resp(next(respostas)))
    monkeypatch.setattr(extract.time, "sleep", lambda s: None)
    assert extract.http_get_json("https://exemplo") == [{"data": "25/11/2026", "valor": "5.8825"}]
