import json

import pytest
from scrapy import Request
from scrapy.http import TextResponse

from gazette.spiders.ms.ms_campo_grande import MsCampoGrandeSpider

FIRST_PAGE_URL = (
    "https://diogrande.campogrande.ms.gov.br/wp-admin/admin-ajax.php"
    "?action=edicoes_json&de=01/01/2024&ate=31/01/2024&start=0"
)


def first_page(records_total):
    records = [
        {"dia": "2024-01-15", "codigodia": i, "numero": str(i), "desctpd": "Normal"}
        for i in range(min(records_total, 10))
    ]
    return TextResponse(
        url=FIRST_PAGE_URL,
        body=json.dumps({"recordsTotal": records_total, "data": records}).encode(),
        encoding="utf-8",
    )


@pytest.mark.parametrize(
    "records_total, expected_starts",
    [
        (0, []),
        (5, []),
        (10, []),
        (11, [10]),
        (20, [10]),
        (25, [10, 20]),
        (30, [10, 20]),
    ],
)
def test_first_page_requests_every_remaining_page(records_total, expected_starts):
    spider = MsCampoGrandeSpider(start="2024-01-01", end="2024-01-31")

    requests = [
        result
        for result in spider.parse(first_page(records_total), start=0)
        if isinstance(result, Request)
    ]

    assert [request.cb_kwargs["start"] for request in requests] == expected_starts
    for request in requests:
        assert request.url.endswith(f"start={request.cb_kwargs['start']}")
