import asyncio
import json
from datetime import date

from scrapy import Request
from scrapy.http import TextResponse

from gazette.items import Gazette
from gazette.spiders.pa.pa_parauapebas import PaParauapebasSpider

LIST_URL = "https://diario.parauapebas.pa.gov.br/api/GerenciamentoPdfs/listar-pdfs"


async def collect_start_requests(spider):
    return [request async for request in spider.start()]


def make_edition(edition_id, publication_date, edition_type=0):
    return {
        "id": edition_id,
        "nomeArquivo": f"{publication_date.replace('-', '.')}.pdf",
        "dataPublicacao": f"{publication_date}T00:00:00",
        "tipo": edition_type,
        "status": 6,
    }


def make_response(editions, page=1, total_pages=1):
    payload = {
        "pagina": page,
        "tamanhoPagina": PaParauapebasSpider.PAGE_SIZE,
        "totalItens": len(editions),
        "totalPaginas": total_pages,
        "itens": editions,
    }
    return TextResponse(
        url=f"{LIST_URL}?pagina={page}",
        body=json.dumps(payload).encode("utf-8"),
        encoding="utf-8",
    )


def split_results(results):
    results = list(results)
    gazettes = [result for result in results if isinstance(result, Gazette)]
    requests = [result for result in results if isinstance(result, Request)]
    return gazettes, requests


def test_start_requests_the_first_page_of_published_editions():
    spider = PaParauapebasSpider()

    start_requests = asyncio.run(collect_start_requests(spider))

    assert len(start_requests) == 1
    assert start_requests[0].url == (
        f"{LIST_URL}?pagina=1&tamanhoPagina=100&status=Publicada"
    )
    assert start_requests[0].cb_kwargs == {"page": 1}


def test_parse_emits_gazettes_with_edition_metadata():
    spider = PaParauapebasSpider(start="2026-12-15", end="2026-12-15")
    editions = [
        make_edition(1521, "2026-12-15"),
        make_edition(1522, "2026-12-15", edition_type=1),
    ]

    gazettes, _ = split_results(spider.parse(make_response(editions), page=1))

    assert [gazette["edition_number"] for gazette in gazettes] == ["1521", "1522"]
    assert [gazette["is_extra_edition"] for gazette in gazettes] == [False, True]
    assert all(gazette["date"] == date(2026, 12, 15) for gazette in gazettes)
    assert all(gazette["power"] == "executive_legislative" for gazette in gazettes)
    assert gazettes[1]["file_urls"] == [
        "https://diario.parauapebas.pa.gov.br/api/Publicacoes/1522/pdf-final"
    ]


def test_parse_skips_editions_after_end_date():
    spider = PaParauapebasSpider(start="2026-12-01", end="2026-12-10")
    editions = [
        make_edition(1521, "2026-12-15"),
        make_edition(1515, "2026-12-10"),
    ]

    gazettes, _ = split_results(spider.parse(make_response(editions), page=1))

    assert [gazette["edition_number"] for gazette in gazettes] == ["1515"]


def test_parse_stops_at_the_first_edition_before_start_date():
    spider = PaParauapebasSpider(start="2026-12-10", end="2026-12-15")
    editions = [
        make_edition(1515, "2026-12-10"),
        make_edition(1513, "2026-12-09"),
        make_edition(1511, "2026-12-08"),
    ]
    response = make_response(editions, page=1, total_pages=16)

    gazettes, requests = split_results(spider.parse(response, page=1))

    assert [gazette["edition_number"] for gazette in gazettes] == ["1515"]
    assert requests == []


def test_parse_requests_the_next_page_while_editions_are_in_range():
    spider = PaParauapebasSpider(start="2026-12-01", end="2026-12-15")
    editions = [make_edition(1515, "2026-12-10")]

    _, requests = split_results(
        spider.parse(make_response(editions, page=1, total_pages=16), page=1)
    )

    assert len(requests) == 1
    assert requests[0].url == f"{LIST_URL}?pagina=2&tamanhoPagina=100&status=Publicada"
    assert requests[0].cb_kwargs == {"page": 2}


def test_parse_does_not_request_beyond_the_last_page():
    spider = PaParauapebasSpider(start="2021-10-15", end="2021-10-20")
    editions = [make_edition(1, "2021-10-15")]

    gazettes, requests = split_results(
        spider.parse(make_response(editions, page=16, total_pages=16), page=16)
    )

    assert [gazette["edition_number"] for gazette in gazettes] == ["1"]
    assert requests == []
