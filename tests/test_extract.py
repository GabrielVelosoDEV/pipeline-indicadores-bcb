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
