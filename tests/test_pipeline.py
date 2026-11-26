import json
import sqlite3
from datetime import date

from bcb_pipeline import run
from bcb_pipeline.config import DATA_INICIAL
from conftest import FakeSGS


def test_pipeline_completo_gera_marts_e_passa_na_qualidade(fake, hoje, paths, monkeypatch):
    monkeypatch.setattr("bcb_pipeline.transform.SQL_DIR", run.ROOT / "sql")
    res = run.executar(full_refresh=True, fetch=fake, hoje=hoje, **paths)
    assert res["falhas"] == 0, res
    dados = json.loads((paths["docs"] / "indicadores.json").read_text())
    assert len(dados["ultimos"]) == 7
    assert dados["mensal"][0]["mes"] == "2012-01"


def test_juro_real_ex_post(fake, hoje, paths):
    run.executar(full_refresh=True, fetch=fake, hoje=hoje, **paths)
    con = sqlite3.connect(paths["db"])
    selic, ipca, juro = con.execute(
        "SELECT selic_meta, ipca_12m, juro_real_ex_post FROM mart_painel_derivado "
        "WHERE ipca_12m IS NOT NULL ORDER BY mes DESC LIMIT 1").fetchone()
    assert juro == round(((1 + selic / 100) / (1 + ipca / 100) - 1) * 100, 2)


def test_datas_futuras_da_selic_sao_descartadas(fake, hoje, paths):
    """O BCB publica a meta Selic com datas futuras; a staging não pode deixá-las passar."""
    run.executar(full_refresh=True, fetch=fake, hoje=hoje, **paths)
    con = sqlite3.connect(paths["db"])
    con.execute("INSERT INTO raw_observacoes VALUES (432, '2099-12-31', '99', '2026-11-25T00:00:00')")
    assert con.execute("SELECT COUNT(*) FROM stg_observacoes WHERE data > date('now')").fetchone()[0] == 0


def test_execucao_incremental_busca_so_o_periodo_recente(fake, hoje, paths):
    run.executar(full_refresh=True, fetch=fake, hoje=hoje, **paths)
    novo = FakeSGS(ultimo_dia=hoje)
    run.executar(full_refresh=False, fetch=novo, hoje=hoje, **paths)
    inicios = {ini for _, ini, _ in novo.chamadas}
    assert DATA_INICIAL not in inicios
    assert all((hoje - ini).days < 200 for ini in inicios)


def test_qualidade_detecta_serie_desatualizada(paths):
    atrasado = FakeSGS(ultimo_dia=date(2026, 1, 10))
    res = run.executar(full_refresh=True, fetch=atrasado, hoje=date(2026, 11, 25), **paths)
    falhas = {(c["serie"], c["teste"]) for c in res["checagens"] if not c["ok"]}
    assert ("dolar_venda", "atualizada") in falhas
