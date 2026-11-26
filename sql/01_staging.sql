-- =============================================================
-- 01_staging.sql — tipagem, limpeza e enriquecimento das observações
-- =============================================================
DROP VIEW IF EXISTS stg_observacoes;
CREATE VIEW stg_observacoes AS
SELECT
    r.codigo,
    s.nome           AS serie,
    s.periodicidade,
    date(r.data)     AS data,
    strftime('%Y-%m', r.data) AS mes,
    CAST(r.valor AS REAL)     AS valor
FROM raw_observacoes r
JOIN ref_series s ON s.codigo = r.codigo
WHERE r.valor IS NOT NULL
  AND TRIM(r.valor) <> ''
  -- a meta Selic é publicada com datas futuras até a próxima reunião do Copom
  AND date(r.data) <= date('now');
