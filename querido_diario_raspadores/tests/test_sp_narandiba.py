import json
from datetime import date

from scrapy.http import Request, TextResponse

from gazette.spiders.sp.sp_narandiba import SpNarandibaSpider

API_URL = "https://diariooficial.narandiba.sp.gov.br/api/edicoes"


def edition(number, raw_date, title=None):
    return {
        "numero": number,
        "titulo": title
        or f"Diário Eletrônico do Município de Narandiba - Edição {number}",
        "data": raw_date,
        "pdf_url": f"/pdfs/DO_Narandiba_Edicao_{number}.pdf",
    }


def make_response(editions, next_page=None):
    body = {"edicoes": editions, "proxima_pagina": next_page}
    return TextResponse(
        url=f"{API_URL}?pagina=1",
        body=json.dumps(body).encode("utf-8"),
        encoding="utf-8",
    )


def test_parse_builds_gazettes_from_the_api():
    spider = SpNarandibaSpider(start="2026-01-01", end="2026-12-31")
    response = make_response(
        [
            edition(1047, "20/11/2026", "Edição 1047 – Extra"),
            edition(1046, "19/11/2026"),
            edition(0, "17/03/2026", "Edição Especial"),
        ]
    )

    gazettes = list(spider.parse(response))

    assert [(g["edition_number"], g["is_extra_edition"]) for g in gazettes] == [
        ("1047", True),
        ("1046", False),
        (None, True),
    ]
    assert gazettes[0]["date"] == date(2026, 11, 20)
    assert gazettes[0]["file_urls"] == [
        "https://diariooficial.narandiba.sp.gov.br/pdfs/DO_Narandiba_Edicao_1047.pdf"
    ]
    assert gazettes[0]["power"] == "executive"


def test_parse_skips_editions_after_end_date_and_stops_at_start_date():
    spider = SpNarandibaSpider(start="2026-11-01", end="2026-11-30")
    response = make_response(
        [
            edition(1052, "04/12/2026"),
            edition(1051, "30/11/2026"),
            edition(1030, "30/10/2026"),
        ],
        next_page=f"{API_URL}?pagina=2",
    )

    results = list(spider.parse(response))

    assert [g["edition_number"] for g in results if not isinstance(g, Request)] == [
        "1051"
    ]
    # the API lists the newest editions first, so there is nothing left to fetch
    assert not any(isinstance(r, Request) for r in results)


def test_parse_follows_the_next_page_while_inside_the_date_range():
    spider = SpNarandibaSpider(start="2026-01-01", end="2026-12-31")
    response = make_response(
        [edition(1046, "19/11/2026")], next_page=f"{API_URL}?pagina=2"
    )

    requests = [r for r in spider.parse(response) if isinstance(r, Request)]

    assert [r.url for r in requests] == [f"{API_URL}?pagina=2"]
