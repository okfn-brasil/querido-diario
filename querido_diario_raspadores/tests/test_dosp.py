import json
from datetime import date
from urllib.parse import parse_qs, urlparse

from scrapy.http import Request, TextResponse

from gazette.spiders.base.dosp import BaseDospSpider


class DospSpiderForTest(BaseDospSpider):
    TERRITORY_ID = "0000000"
    name = "dosp_test"
    start_date = date(2026, 9, 1)
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/example"]


def make_response(body):
    return TextResponse(
        url="https://dosp.com.br/api/index.php/dioe.js/1",
        body=body.encode("utf-8"),
        encoding="utf-8",
    )


def api_payload():
    return {
        "data": [
            {
                "data": "2026-09-10",
                "edicao_do": "123",
                "flag_extra": 0,
                "iddo": 42,
            }
        ]
    }


def test_parse_json_accepts_current_raw_javascript_response():
    spider = DospSpiderForTest(end="2026-09-12")
    response = make_response(f"parseResponse({json.dumps(api_payload())});")

    gazettes = list(spider.parse_json(response))

    assert len(gazettes) == 1
    assert gazettes[0]["date"] == date(2026, 9, 10)
    assert gazettes[0]["file_urls"] == ["https://dosp.com.br/exibe_do.php?i=NDI=.pdf"]


def test_parse_json_keeps_compatibility_with_legacy_paragraph_response():
    spider = DospSpiderForTest(end="2026-09-12")
    response = make_response(f"<p>parseResponse({json.dumps(api_payload())});</p>")

    assert len(list(spider.parse_json(response))) == 1


PORTAL_HTML = """
<html>
<body>
<section class="cartao destaque">
  <h2>Diário Eletrônico nº 1908</h2>
  <a class="botao cheio" href="https://dosp.com.br/diario/sp/dourado/2026-12-21/ed-1908-923791-eb09aa7af051.pdf">Abrir</a>
</section>
<article class="cartao edicao">
  <h3><a href="https://dosp.com.br/diario/sp/dourado/2026-12-17/ed-1906a-922601-baad32e6f496.pdf">Diário Eletrônico nº 1906A</a> <span class="etiqueta">Edição extra</span></h3>
  <a class="botao cheio" href="https://dosp.com.br/diario/sp/dourado/2026-12-17/ed-1906a-922601-baad32e6f496.pdf">Abrir PDF</a>
</article>
<article class="cartao edicao">
  <h3><a href="https://dosp.com.br/diario/sp/dourado/2026-12-17/ed-1906-922587-6e774ef9b841.pdf">Diário Eletrônico nº 1906</a></h3>
  <p><span class="oculto">17/12/2026, </span>Quinta-feira</p>
  <a class="botao cheio" href="https://dosp.com.br/diario/sp/dourado/2026-12-17/ed-1906-922587-6e774ef9b841.pdf">Abrir PDF</a>
</article>
<article class="cartao edicao">
  <h3><a href="https://dosp.com.br/exibe_do.php?i=ODk1MDYz">Diário Eletrônico nº 1869</a></h3>
  <p><span class="oculto">16/10/2026, </span>Sexta-feira</p>
  <a class="botao cheio" href="https://dosp.com.br/exibe_do.php?i=ODk1MDYz">Abrir PDF<span class="oculto"> de Diário Eletrônico nº 1869, 16/10/2026</span></a>
</article>
<nav class="paginas">
  <a rel="next" href="/example?p=2#edicoes">Próxima</a>
</nav>
</body>
</html>
"""


def make_portal_response(url):
    return TextResponse(url=url, body=PORTAL_HTML.encode("utf-8"), encoding="utf-8")


def test_parse_requests_filtered_portal_listing():
    spider = DospSpiderForTest(start="2026-12-17", end="2026-12-21")
    response = make_portal_response(
        "https://www.imprensaoficialmunicipal.com.br/example"
    )

    requests = list(spider.parse(response))

    assert len(requests) == 1
    assert requests[0].url == (
        "https://www.imprensaoficialmunicipal.com.br/example"
        "?de=2026-12-17&ate=2026-12-21"
    )


def test_parse_portal_extracts_featured_and_extra_editions():
    spider = DospSpiderForTest(start="2026-10-16", end="2026-12-21")
    response = make_portal_response(
        "https://www.imprensaoficialmunicipal.com.br/example"
        "?de=2026-10-16&ate=2026-12-21"
    )

    results = list(spider.parse_portal(response))
    gazettes = [item for item in results if not isinstance(item, Request)]
    requests = [item for item in results if isinstance(item, Request)]

    assert [item["edition_number"] for item in gazettes] == [
        "1908",
        "1906A",
        "1906",
        "1869",
    ]
    assert gazettes[1]["is_extra_edition"] is True
    assert gazettes[2]["is_extra_edition"] is False
    assert gazettes[3]["date"] == date(2026, 10, 16)
    assert gazettes[3]["file_urls"] == ["https://dosp.com.br/exibe_do.php?i=ODk1MDYz"]
    next_query = parse_qs(urlparse(requests[0].url).query)
    assert next_query["p"] == ["2"]
    assert next_query["de"] == ["2026-10-16"]
    assert next_query["ate"] == ["2026-12-21"]
