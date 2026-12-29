import asyncio
import json
from datetime import date

from scrapy.http import TextResponse

from gazette.spiders.es.es_associacao_municipios import EsAssociacaoMunicipiosSpider
from gazette.spiders.es.es_serra import EsSerraSpider


async def collect_start_requests(spider):
    return [request async for request in spider.start()]


def parse(spider, payload):
    (request,) = asyncio.run(collect_start_requests(spider))
    response = TextResponse(
        url=request.url,
        request=request,
        body=json.dumps(payload).encode("utf-8"),
        encoding="utf-8",
    )
    return list(spider.parse(response, **request.cb_kwargs))


def edition(id, number, supplement):
    return {"id": id, "numero": number, "suplemento": supplement}


def test_association_requests_its_own_section_of_the_state_portal():
    spider = EsAssociacaoMunicipiosSpider(start="2026-12-28", end="2026-12-28")

    (request,) = asyncio.run(collect_start_requests(spider))

    assert request.url == (
        "https://ioes.dio.es.gov.br/apifront/portal/edicoes/edicoes_from_data/"
        "2026-12-28.json?subtheme=dom"
    )


def test_association_day_with_regular_and_extra_editions():
    spider = EsAssociacaoMunicipiosSpider(start="2026-12-28", end="2026-12-28")
    payload = {
        "erro": False,
        "itens": [edition(11773, 3155, 1), edition(11769, 3155, 0)],
    }

    extra, regular = parse(spider, payload)

    assert extra["is_extra_edition"] is True
    assert regular["is_extra_edition"] is False
    assert regular["date"] == date(2026, 12, 28)
    assert regular["edition_number"] == 3155
    assert regular["file_urls"] == [
        "https://ioes.dio.es.gov.br/portal/edicoes/download/11769"
    ]
    assert regular["power"] == extra["power"] == "executive_legislative"


def test_day_without_edition():
    spider = EsAssociacaoMunicipiosSpider(start="2026-12-27", end="2026-12-27")

    assert parse(spider, {"erro": True, "itens": []}) == []


def test_other_cities_of_the_base_stay_with_the_executive_power():
    spider = EsSerraSpider(start="2026-12-23", end="2026-12-23")

    (gazette,) = parse(spider, {"erro": False, "itens": [edition(11763, 1448, 0)]})

    assert gazette["power"] == "executive"
