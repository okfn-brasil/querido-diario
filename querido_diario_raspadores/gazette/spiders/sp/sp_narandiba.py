import re
from datetime import date, datetime

import scrapy

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider


class SpNarandibaSpider(BaseGazetteSpider):
    TERRITORY_ID = "3532207"
    name = "sp_narandiba"
    allowed_domains = ["diariooficial.narandiba.sp.gov.br"]
    start_urls = ["https://diariooficial.narandiba.sp.gov.br/api/edicoes?pagina=1"]
    start_date = date(2019, 9, 13)

    EXTRA_EDITION_REGEX = re.compile(r"extra|especial", re.IGNORECASE)

    def parse(self, response):
        data = response.json()
        reached_start_date = False

        for edition in data["edicoes"]:
            edition_date = datetime.strptime(edition["data"], "%d/%m/%Y").date()

            if edition_date < self.start_date:
                # the API lists editions from the newest to the oldest
                reached_start_date = True
                continue

            if edition_date > self.end_date:
                continue

            yield Gazette(
                date=edition_date,
                # special editions have `numero` 0
                edition_number=str(edition["numero"]) if edition["numero"] else None,
                file_urls=[response.urljoin(edition["pdf_url"])],
                is_extra_edition=bool(
                    self.EXTRA_EDITION_REGEX.search(edition["titulo"])
                ),
                power="executive",
            )

        next_page = data.get("proxima_pagina")
        if next_page and not reached_start_date:
            yield scrapy.Request(response.urljoin(next_page))
