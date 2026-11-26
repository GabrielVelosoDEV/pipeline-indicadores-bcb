# Pipeline de indicadores econômicos (Banco Central)

**Pipeline ETL automatizado que coleta, trata, valida e publica indicadores econômicos brasileiros todo dia útil.**

[![Pipeline de dados](https://github.com/GabrielVelosoDEV/pipeline-indicadores-bcb/actions/workflows/pipeline.yml/badge.svg)](https://github.com/GabrielVelosoDEV/pipeline-indicadores-bcb/actions/workflows/pipeline.yml)
![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.12-blue)
![SQL](https://img.shields.io/badge/SQL-SQLite-003B57)
![Dependências](https://img.shields.io/badge/depend%C3%AAncias-s%C3%B3%20biblioteca%20padr%C3%A3o-success)

🔗 **Dashboard ao vivo:** https://gabrielvelosodev.github.io/pipeline-indicadores-bcb/

---

## O que o projeto faz

Todo dia útil, às 19h17 (horário de Brasília), o GitHub Actions executa o pipeline:

```
 API SGS / Banco Central
        │  extract.py   janelas de 10 anos, retentativa exponencial, modo incremental
        ▼
 raw_observacoes        upsert idempotente; revisões do BCB sobrescrevem o valor antigo
        │  sql/01_staging.sql   tipagem, limpeza, corte de datas futuras
        ▼
 stg_observacoes
        │  sql/02_marts.sql     agregações mensais, juro real, variações em 12 meses
        ▼
 mart_painel_mensal · mart_painel_derivado · mart_ultimos_valores
        │  quality.py   checagens por série (dados, faixa plausível, atualização, lacunas)
        ▼
 docs/data/*.json  ──►  dashboard no GitHub Pages
 data/warehouse/observacoes.csv  ──►  estado versionado no Git (histórico auditável)
```

Se alguma checagem de qualidade falhar, o job termina com erro e **os dados não são publicados**. O dashboard nunca mostra
uma carga quebrada.

## Séries coletadas

| Código SGS | Série | Periodicidade |
|---|---|---|
| 432 | Meta Selic definida pelo Copom (% a.a.) | diária |
| 1 | Dólar comercial, PTAX venda (R$/US$) | diária |
| 433 | IPCA, variação mensal (%) | mensal |
| 13522 | IPCA acumulado em 12 meses (%) | mensal |
| 189 | IGP-M, variação mensal (%) | mensal |
| 24369 | Taxa de desocupação, PNAD Contínua (%) | mensal |
| 24364 | IBC-Br com ajuste sazonal (índice) | mensal |

Para incluir uma série nova basta adicionar uma linha em [`config.py`](src/bcb_pipeline/config.py).

## Decisões de engenharia

- **Carga incremental com janela de revisão.** Cada execução busca só os últimos 60 dias de cada série. Isso reduz chamadas
  à API e ainda captura revisões que o Banco Central publica depois.
- **Respeito aos limites da API.** O SGS aceita no máximo 10 anos por consulta em séries diárias; o extrator divide o
  período em janelas automaticamente.
- **Idempotência.** Rodar o pipeline duas vezes produz o mesmo resultado: a carga usa `INSERT ... ON CONFLICT DO UPDATE`.
- **Datas futuras.** A meta Selic é publicada com datas até a próxima reunião do Copom; a camada staging descarta essas datas.
- **Estado versionado.** As observações ficam em um CSV no repositório, então cada atualização vira um commit e dá para
  ver exatamente o que mudou em cada dia.
- **Zero dependências em produção.** Só a biblioteca padrão do Python (`urllib`, `sqlite3`, `csv`, `json`); `pytest` só
  para os testes.

## Testes

12 testes com `pytest` usando uma **API falsa** que simula o SGS, sem acessar a internet:

- divisão de períodos em janelas de até 10 anos;
- formato real da resposta da API (amostra capturada em `tests/fixtures`) e retentativa quando ela responde algo que não é JSON;
- upsert idempotente e aplicação de revisões;
- pipeline completo do início ao fim, cálculo do juro real e corte de datas futuras;
- modo incremental buscando só o período recente;
- detecção de série desatualizada pela camada de qualidade.

```bash
pip install pytest
pytest -q
```

## Como rodar localmente

```bash
git clone https://github.com/GabrielVelosoDEV/pipeline-indicadores-bcb.git
cd pipeline-indicadores-bcb
PYTHONPATH=src python -m bcb_pipeline.run                  # incremental
PYTHONPATH=src python -m bcb_pipeline.run --full-refresh   # todo o histórico desde 2012
```

O banco SQLite fica em `data/warehouse/indicadores.db` e pode ser aberto em qualquer cliente SQL (DBeaver, DB Browser) ou
conectado ao Power BI via ODBC.

## Estrutura

```
├── src/bcb_pipeline/
│   ├── config.py      catálogo de séries e limites de qualidade
│   ├── extract.py     cliente da API SGS
│   ├── load.py        carga e estado
│   ├── transform.py   execução das camadas SQL
│   ├── quality.py     checagens de qualidade
│   ├── export.py      JSON para o dashboard
│   └── run.py         orquestração (CLI)
├── sql/               staging e marts
├── tests/             testes com API simulada
├── data/warehouse/    estado versionado (observacoes.csv)
├── docs/              dashboard (GitHub Pages)
└── .github/workflows/ pipeline agendado e CI
```

## Fonte

[Banco Central do Brasil — SGS](https://www3.bcb.gov.br/sgspub/), dados públicos.

---

Feito por **Gabriel Veloso** · [LinkedIn](https://www.linkedin.com/in/gabrielvelosodev/) · [GitHub](https://github.com/GabrielVelosoDEV)
