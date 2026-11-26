-- =============================================================
-- 02_marts.sql — tabelas analíticas
-- =============================================================

-- Painel mensal: uma linha por mês com todos os indicadores
DROP TABLE IF EXISTS mart_painel_mensal;
CREATE TABLE mart_painel_mensal AS
WITH ultimo_do_mes AS (           -- último valor de cada série diária no mês
    SELECT serie, mes, valor
    FROM (
        SELECT serie, mes, valor,
               ROW_NUMBER() OVER (PARTITION BY serie, mes ORDER BY data DESC) AS rn
        FROM stg_observacoes
        WHERE periodicidade = 'diaria'
    ) WHERE rn = 1
),
media_do_mes AS (
    SELECT serie, mes, AVG(valor) AS valor
    FROM stg_observacoes
    WHERE periodicidade = 'diaria'
    GROUP BY serie, mes
),
mensais AS (
    SELECT serie, mes, valor FROM stg_observacoes WHERE periodicidade = 'mensal'
),
meses AS (SELECT DISTINCT mes FROM stg_observacoes)
SELECT
    m.mes,
    (SELECT valor FROM ultimo_do_mes WHERE serie = 'selic_meta'  AND mes = m.mes) AS selic_meta,
    (SELECT ROUND(valor, 4) FROM media_do_mes WHERE serie = 'dolar_venda' AND mes = m.mes) AS dolar_medio,
    (SELECT valor FROM ultimo_do_mes WHERE serie = 'dolar_venda' AND mes = m.mes) AS dolar_fim,
    (SELECT valor FROM mensais WHERE serie = 'ipca_mensal' AND mes = m.mes) AS ipca_mensal,
    (SELECT valor FROM mensais WHERE serie = 'ipca_12m'    AND mes = m.mes) AS ipca_12m,
    (SELECT valor FROM mensais WHERE serie = 'igpm_mensal' AND mes = m.mes) AS igpm_mensal,
    (SELECT valor FROM mensais WHERE serie = 'desocupacao' AND mes = m.mes) AS desocupacao,
    (SELECT valor FROM mensais WHERE serie = 'ibc_br'      AND mes = m.mes) AS ibc_br
FROM meses m
ORDER BY m.mes;

-- Métricas derivadas: juro real ex-post e variações em 12 meses
DROP TABLE IF EXISTS mart_painel_derivado;
CREATE TABLE mart_painel_derivado AS
SELECT
    p.*,
    ROUND(((1 + selic_meta / 100.0) / (1 + ipca_12m / 100.0) - 1) * 100, 2)        AS juro_real_ex_post,
    ROUND((dolar_medio / LAG(dolar_medio, 12) OVER (ORDER BY mes) - 1) * 100, 2)   AS dolar_var_12m,
    ROUND((ibc_br / LAG(ibc_br, 12) OVER (ORDER BY mes) - 1) * 100, 2)             AS ibc_br_var_12m
FROM mart_painel_mensal p;

-- Último valor de cada série, com comparação ao período anterior
DROP TABLE IF EXISTS mart_ultimos_valores;
CREATE TABLE mart_ultimos_valores AS
WITH ordenado AS (
    SELECT codigo, serie, data, valor,
           ROW_NUMBER() OVER (PARTITION BY codigo ORDER BY data DESC) AS rn
    FROM stg_observacoes
)
SELECT
    a.codigo, a.serie, s.descricao, s.unidade, s.periodicidade,
    a.data       AS data_ultimo,
    a.valor      AS valor_ultimo,
    b.data       AS data_anterior,
    b.valor      AS valor_anterior,
    ROUND(a.valor - b.valor, 4) AS variacao
FROM ordenado a
JOIN ref_series s ON s.codigo = a.codigo
LEFT JOIN ordenado b ON b.codigo = a.codigo AND b.rn = 2
WHERE a.rn = 1;
