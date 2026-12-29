import asyncio
from datetime import date
from urllib.parse import parse_qs

from scrapy.dupefilters import RFPDupeFilter
from scrapy.http import HtmlResponse

from gazette.spiders.es.es_vitoria import EsVitoriaSpider

URL = "https://diariooficial.vitoria.es.gov.br/"


async def collect_start_requests(spider):
    return [request async for request in spider.start()]


def make_response(request, dates=(), pages=()):
    rows = "".join(
        f'<tr><td><a href="ExibirArquivo.aspx?qs={day}">'
        f"<span>Diário Oficial publicado em {day}</span></a></td></tr>"
        for day in dates
    )
    items = "".join(f"<li>{page}</li>" for page in pages)
    pagination = f'<ul class="pagination">{items}</ul>' if pages else ""
    return HtmlResponse(
        url=URL,
        request=request,
        body=(
            '<form method="post" action="./">'
            '<input type="hidden" name="__VIEWSTATE" value="estado" />'
            f"<table><tbody>{rows}</tbody></table>{pagination}</form>"
        ),
        encoding="utf-8",
    )


def follow(request, **kwargs):
    response = make_response(request, **kwargs)
    return list(request.callback(response, **request.cb_kwargs))


def test_each_month_opens_the_page_in_its_own_session():
    spider = EsVitoriaSpider(start="2023-12-15", end="2024-01-10")

    requests = asyncio.run(collect_start_requests(spider))

    assert [request.url for request in requests] == [URL, URL]
    assert [request.method for request in requests] == ["GET", "GET"]
    assert [request.meta["cookiejar"] for request in requests] == [
        (2023, 12),
        (2024, 1),
    ]


def test_months_of_the_same_year_are_not_discarded_as_duplicates():
    spider = EsVitoriaSpider(start="2026-01-01", end="2026-12-28")
    dupefilter = RFPDupeFilter()

    page_requests = asyncio.run(collect_start_requests(spider))
    year_requests = [follow(request)[0] for request in page_requests]
    month_requests = [follow(request)[0] for request in year_requests]

    for requests in (page_requests, year_requests, month_requests):
        kept = [
            request
            for request in requests
            if request.dont_filter or not dupefilter.request_seen(request)
        ]
        assert len(kept) == 12


def test_month_is_read_to_the_last_page_in_the_session_that_opened_it():
    spider = EsVitoriaSpider(start="2026-12-01", end="2026-12-28")

    (page_request,) = asyncio.run(collect_start_requests(spider))
    (year_request,) = follow(page_request)
    (month_request,) = follow(year_request)
    *first_page, next_request = follow(
        month_request,
        dates=["28/12/2026", "10/12/2026"],
        pages=["<span>1</span>", "<a>2</a>"],
    )
    second_page = follow(
        next_request,
        dates=["09/12/2026", "01/12/2026"],
        pages=["<a>1</a>", "<span>2</span>"],
    )

    session = page_request.meta["cookiejar"]
    for request in (year_request, month_request, next_request):
        assert request.meta["cookiejar"] == session

    assert parse_qs(year_request.body.decode())[spider.FORM_PARAM_YEAR] == ["2026"]
    assert parse_qs(month_request.body.decode())[spider.FORM_PARAM_MONTH] == ["12"]
    assert parse_qs(next_request.body.decode())["__EVENTARGUMENT"] == ["Page$2"]
    assert [gazette["date"] for gazette in first_page + second_page] == [
        date(2026, 12, 28),
        date(2026, 12, 10),
        date(2026, 12, 9),
        date(2026, 12, 1),
    ]
