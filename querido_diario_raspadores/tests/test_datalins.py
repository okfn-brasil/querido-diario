import asyncio
from datetime import date
from urllib.parse import parse_qs, urlparse

import pytest
from scrapy.http import HtmlResponse, Request

from gazette.items import Gazette
from gazette.spiders.to.to_cachoeirinha import ToCachoeirinhaSpider
from gazette.spiders.to.to_praia_norte import ToPraiaNorteSpider
from gazette.spiders.to.to_riachinho import ToRiachinhoSpider


def make_response(spider, rows=(), next_page=False):
    table_rows = "".join(f"""
        <tr>
            <td>{raw_date}</td><td>{number}</td><td>Diário</td><td>10</td>
            <td><a href="/diariooficial/{document_id}">Visualizar</a></td>
        </tr>
        """ for raw_date, number, document_id in rows)
    pagination = (
        '<a rel="next" href="?descricao=&amp;data1=2026-12-01'
        '&amp;data2=2026-12-23&amp;page=2">Próximo</a>'
        if next_page
        else ""
    )
    return HtmlResponse(
        url=f"{spider.base_url}/diariooficial?bt=1",
        body=(
            f'<div id="pesquisa"><table><tbody>{table_rows}</tbody></table>'
            f"{pagination}</div>"
        ),
        encoding="utf-8",
    )


async def collect_start(spider):
    return [item async for item in spider.start()]


@pytest.mark.parametrize(
    "spider_class,territory_id",
    [
        (ToPraiaNorteSpider, "1718303"),
        (ToCachoeirinhaSpider, "1703826"),
        (ToRiachinhoSpider, "1718550"),
    ],
)
def test_search_uses_requested_dates(spider_class, territory_id):
    spider = spider_class(start="2026-12-01", end="2026-12-23")
    assert spider.TERRITORY_ID == territory_id
    assert spider.allowed_domains == [urlparse(spider.base_url).hostname]
    results = asyncio.run(collect_start(spider))
    assert len(results) == 1
    assert parse_qs(urlparse(results[0].url).query) == {
        "data1": ["2026-12-01"],
        "data2": ["2026-12-23"],
        "bt": ["1"],
    }


def make_edition_response(request, pdf_link):
    markup = f'<div id="link" lnk="{pdf_link}"></div>' if pdf_link else ""
    return HtmlResponse(url=request.url, body=markup, encoding="utf-8")


def test_parse_filters_dates_and_preserves_extra_editions():
    spider = ToRiachinhoSpider(start="2026-11-13", end="2026-11-13")
    response = make_response(
        spider,
        [
            ("14/11/2026", "Nº 545", "1"),
            ("13/11/2026", "Nº 544", "2"),
            ("13/11/2026", "Nº 544-EXTRA", "3"),
            ("12/11/2026", "Nº 543", "4"),
        ],
    )
    requests = list(spider.parse(response))
    assert [r.url for r in requests] == [
        "https://riachinho.to.gov.br/diariooficial/2",
        "https://riachinho.to.gov.br/diariooficial/3",
    ]
    items = [
        item
        for i, request in enumerate(requests, 2)
        for item in request.callback(
            make_edition_response(request, f"/storage/documentos/{i}.pdf"),
            **request.cb_kwargs,
        )
    ]

    assert all(isinstance(item, Gazette) for item in items)
    assert all(item["date"] == date(2026, 11, 13) for item in items)
    assert [item["edition_number"] for item in items] == ["544", "544"]
    assert [item["is_extra_edition"] for item in items] == [False, True]
    assert [item["file_urls"][0] for item in items] == [
        "https://riachinho.to.gov.br/storage/documentos/2.pdf",
        "https://riachinho.to.gov.br/storage/documentos/3.pdf",
    ]


def test_pagination_restores_search_parameter():
    spider = ToPraiaNorteSpider(start="2026-12-01", end="2026-12-23")
    results = list(spider.parse(make_response(spider, next_page=True)))
    assert len(results) == 1
    assert isinstance(results[0], Request)
    assert parse_qs(urlparse(results[0].url).query) == {
        "data1": ["2026-12-01"],
        "data2": ["2026-12-23"],
        "page": ["2"],
        "bt": ["1"],
    }


def test_no_results_and_invalid_date():
    spider = ToPraiaNorteSpider()
    assert list(spider.parse(make_response(spider))) == []
    response = make_response(spider, [("invalid", "Nº 1", "42")])
    assert list(spider.parse(response)) == []


@pytest.mark.parametrize(
    "spider_class,document_id,publication_date,number",
    [
        (ToCachoeirinhaSpider, "85", date(2020, 5, 27), "012"),
        (ToRiachinhoSpider, "721", date(2024, 3, 1), "204"),
        (ToRiachinhoSpider, "1322", date(2026, 1, 27), "435"),
    ],
)
def test_verified_date_corrections_are_emitted_once(
    spider_class, document_id, publication_date, number
):
    spider = spider_class(
        start=publication_date.isoformat(), end=publication_date.isoformat()
    )
    results = asyncio.run(collect_start(spider))
    corrected, request = results
    assert isinstance(request, Request)
    assert isinstance(corrected, Request)
    assert corrected.url == f"{spider.base_url}/diariooficial/{document_id}"
    assert corrected.cb_kwargs == {
        "gazette_date": publication_date,
        "raw_number": number,
    }
    item = list(
        corrected.callback(
            make_edition_response(corrected, "/storage/documentos/edition.pdf"),
            **corrected.cb_kwargs,
        )
    )[0]
    assert item["date"] == publication_date
    assert item["edition_number"] == number
    response = make_response(
        spider, [(publication_date.strftime("%d/%m/%Y"), number, document_id)]
    )
    assert list(spider.parse(response)) == []


@pytest.mark.parametrize("pdf_link", [None, "/documentos/123?b=1"])
def test_does_not_emit_html_download_as_gazette(pdf_link):
    spider = ToCachoeirinhaSpider()
    request = spider.edition_request("6477", date(2026, 12, 9), "836")
    response = make_edition_response(request, pdf_link)
    assert list(request.callback(response, **request.cb_kwargs)) == []
