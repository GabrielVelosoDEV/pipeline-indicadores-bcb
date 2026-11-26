import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bcb_pipeline.config import POR_CODIGO  # noqa: E402

# valores "típicos" por série, usados pelo fetcher falso
BASE = {432: 10.5, 1: 5.2, 433: 0.4, 13522: 4.5, 189: 0.5, 24369: 8.0, 24364: 140.0}


class FakeSGS:
    """Simula a API do SGS: devolve dados determinísticos para o intervalo pedido."""

    def __init__(self, ultimo_dia: date, selic_futura_ate: date | None = None):
        self.ultimo_dia = ultimo_dia
        self.selic_futura_ate = selic_futura_ate
        self.chamadas: list[tuple[int, date, date]] = []

    def __call__(self, url: str) -> list[dict]:
        u = urlparse(url)
        codigo = int(u.path.split("bcdata.sgs.")[1].split("/")[0])
        q = parse_qs(u.query)
        ini = datetime.strptime(q["dataInicial"][0], "%d/%m/%Y").date()
        fim = datetime.strptime(q["dataFinal"][0], "%d/%m/%Y").date()
        self.chamadas.append((codigo, ini, fim))
        serie = POR_CODIGO[codigo]
        limite = self.ultimo_dia
        if codigo == 432 and self.selic_futura_ate:
            limite = self.selic_futura_ate          # BCB publica a meta com datas futuras
        fim = min(fim, limite)
        out, d = [], ini
        while d <= fim:
            if serie.periodicidade == "mensal":
                if d.day == 1 and d <= self.ultimo_dia.replace(day=1) - timedelta(days=31):
                    out.append({"data": d.strftime("%d/%m/%Y"), "valor": f"{BASE[codigo]:.2f}"})
            elif d.weekday() < 5:
                out.append({"data": d.strftime("%d/%m/%Y"), "valor": f"{BASE[codigo]:.4f}"})
            d += timedelta(days=1)
        return out


@pytest.fixture
def hoje():
    return date(2026, 11, 25)


@pytest.fixture
def fake(hoje):
    return FakeSGS(ultimo_dia=hoje, selic_futura_ate=hoje + timedelta(days=14))


@pytest.fixture
def paths(tmp_path):
    return {"estado": tmp_path / "obs.csv", "db": tmp_path / "w.db", "docs": tmp_path / "docs"}
