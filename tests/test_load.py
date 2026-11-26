from bcb_pipeline.load import conectar, exportar_csv, importar_csv, upsert


def test_upsert_idempotente_e_aplica_revisoes(tmp_path):
    con = conectar()
    upsert(con, [{"codigo": 433, "data": "01/10/2026", "valor": "0.14"}])
    upsert(con, [{"codigo": 433, "data": "01/10/2026", "valor": "0.14"}])
    assert con.execute("SELECT COUNT(*) FROM raw_observacoes").fetchone()[0] == 1
    upsert(con, [{"codigo": 433, "data": "01/10/2026", "valor": "0.16"}])  # revisão do BCB
    assert con.execute("SELECT valor FROM raw_observacoes").fetchone()[0] == "0.16"


def test_estado_csv_ida_e_volta(tmp_path):
    con = conectar()
    upsert(con, [{"codigo": 1, "data": "25/11/2026", "valor": "5.8825"}])
    arq = tmp_path / "obs.csv"
    assert exportar_csv(con, arq) == 1
    con2 = conectar()
    assert importar_csv(con2, arq) == 1
    assert con2.execute("SELECT data, valor FROM raw_observacoes").fetchone() == ("2026-11-25", "5.8825")
