import asyncio
import json
from datetime import date

import pytest
from scrapy.exceptions import NotConfigured
from scrapy.http import TextResponse

from gazette.spiders.base.procede import BaseProcedeSpider


class ProcedeSpiderForTest(BaseProcedeSpider):
    TERRITORY_ID = "2903003"
    name = "procede_test"
    entity = "camarabarradomendes"
    power = "legislative"
    start_date = date(2026, 11, 15)


async def collect_start_requests(spider):
    return [request async for request in spider.start()]


def make_response(
    payload,
    url="https://apipref.procede.api.br/portal/diario-oficial/camarabarradomendes/calendario?ano=2026&mes=12",
):
    return TextResponse(
        url=url,
        body=json.dumps(payload).encode("utf-8"),
        encoding="utf-8",
    )


def test_missing_entity_raises_not_configured():
    class MissingEntitySpider(BaseProcedeSpider):
        TERRITORY_ID = "2903003"
        name = "missing_entity"
        power = "executive"
        start_date = date(2026, 1, 1)

    with pytest.raises(NotConfigured):
        MissingEntitySpider()


def test_missing_power_raises_not_configured():
    class MissingPowerSpider(BaseProcedeSpider):
        TERRITORY_ID = "2903003"
        name = "missing_power"
        entity = "irece"
        start_date = date(2026, 1, 1)

    with pytest.raises(NotConfigured):
        MissingPowerSpider()


def test_start_builds_monthly_calendar_requests():
    spider = ProcedeSpiderForTest(start="2026-11-15", end="2026-12-16")

    requests = asyncio.run(collect_start_requests(spider))

    assert [req.url for req in requests] == [
        "https://apipref.procede.api.br/portal/diario-oficial/camarabarradomendes/calendario?ano=2026&mes=11",
        "https://apipref.procede.api.br/portal/diario-oficial/camarabarradomendes/calendario?ano=2026&mes=12",
    ]


def test_parse_yields_regular_and_extra_editions_with_encoded_urls():
    spider = ProcedeSpiderForTest(start="2026-12-01", end="2026-12-31")
    payload = {
        "dias": [
            {
                "codigo": 450232,
                "data": "2026-12-16",
                "edicao": 739,
                "resumo": "ELEIÇÃO DA MESA DIRETORA",
                "parte1": "http://procede.api.br/pdfGateway/camarabarradomendes/publicacoes/Diario Oficial - Ed 739.pdf",
                "parte2": "http://procede.api.br/pdfGateway/camarabarradomendes/publicacoes/Diario Oficial - Ed 739 Extra.pdf",
            }
        ]
    }

    items = list(spider.parse(make_response(payload)))

    assert len(items) == 2
    regular, extra = items
    assert regular["date"] == date(2026, 12, 16)
    assert regular["edition_number"] == "739"
    assert regular["is_extra_edition"] is False
    assert regular["power"] == "legislative"
    assert regular["file_urls"] == [
        "http://procede.api.br/pdfGateway/camarabarradomendes/publicacoes/Diario%20Oficial%20-%20Ed%20739.pdf"
    ]

    assert extra["date"] == date(2026, 12, 16)
    assert extra["edition_number"] == "739"
    assert extra["is_extra_edition"] is True
    assert extra["power"] == "legislative"
    assert extra["file_urls"] == [
        "http://procede.api.br/pdfGateway/camarabarradomendes/publicacoes/Diario%20Oficial%20-%20Ed%20739%20Extra.pdf"
    ]


def test_parse_filters_dates_outside_requested_range():
    spider = ProcedeSpiderForTest(start="2026-12-04", end="2026-12-10")
    payload = {
        "dias": [
            {
                "codigo": 1,
                "data": "2026-12-03",
                "edicao": 737,
                "parte1": "http://procede.api.br/pdfGateway/camarabarradomendes/publicacoes/Ed737.pdf",
                "parte2": None,
            },
            {
                "codigo": 2,
                "data": "2026-12-04",
                "edicao": 738,
                "parte1": "http://procede.api.br/pdfGateway/camarabarradomendes/publicacoes/Ed738.pdf",
                "parte2": None,
            },
            {
                "codigo": 3,
                "data": "2026-12-16",
                "edicao": 739,
                "parte1": "http://procede.api.br/pdfGateway/camarabarradomendes/publicacoes/Ed739.pdf",
                "parte2": None,
            },
        ]
    }

    items = list(spider.parse(make_response(payload)))

    assert len(items) == 1
    assert items[0]["date"] == date(2026, 12, 4)
    assert items[0]["edition_number"] == "738"


def test_parse_handles_empty_dias_and_missing_edition_number():
    spider = ProcedeSpiderForTest(start="2026-12-01", end="2026-12-31")
    assert list(spider.parse(make_response({"dias": []}))) == []

    payload = {
        "dias": [
            {
                "codigo": 99,
                "data": "2026-12-10",
                "edicao": None,
                "parte1": "https://pdd.procede.org/diarios/camarabarradomendes/Ed.pdf",
                "parte2": None,
            }
        ]
    }
    items = list(spider.parse(make_response(payload)))
    assert len(items) == 1
    assert items[0]["edition_number"] == ""
    assert items[0]["is_extra_edition"] is False
