import re
from datetime import datetime
from urllib.parse import urlencode, urlparse

import scrapy
from scrapy.exceptions import NotConfigured
from w3lib.url import add_or_replace_parameter

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider


class BaseDatalinsSpider(BaseGazetteSpider):
    # Municipalities sometimes publish an edition with an incorrect date in
    # the search index. Subclasses can supply dates verified in the PDFs.
    # document ID: (publication date, edition number)
    corrected_editions = {}
    power = "executive_legislative"

    def __init__(self, *args, **kwargs):
        if not hasattr(self, "base_url"):
            raise NotConfigured("Please set a value for `base_url`")

        self.allowed_domains = [urlparse(self.base_url).hostname]
        super().__init__(*args, **kwargs)

    async def start(self):
        # The search form filters by the dates stored in the portal, not
        # necessarily by the dates printed on the documents.
        for document_id, (
            gazette_date,
            edition_number,
        ) in self.corrected_editions.items():
            if self.start_date <= gazette_date <= self.end_date:
                yield self.edition_request(document_id, gazette_date, edition_number)

        params = urlencode(
            {
                "descricao": "",
                "data1": self.start_date.isoformat(),
                "data2": self.end_date.isoformat(),
                "bt": 1,
            }
        )
        yield scrapy.Request(f"{self.base_url}/diariooficial?{params}")

    def edition_request(self, document_id, gazette_date, raw_number):
        return scrapy.Request(
            f"{self.base_url}/diariooficial/{document_id}",
            callback=self.parse_edition,
            cb_kwargs={"gazette_date": gazette_date, "raw_number": raw_number},
        )

    def parse_edition(self, response, gazette_date, raw_number):
        # The download button sometimes returns an HTML iframe instead of the
        # file itself. Use the PDF viewer's explicit source URL.
        pdf_link = response.css("#link::attr(lnk)").get()
        if not pdf_link or not urlparse(pdf_link).path.lower().endswith(".pdf"):
            self.logger.warning("Missing PDF link in %s", response.url)
            return

        pdf_url = response.urljoin(pdf_link)

        edition_number = re.search(r"\d+(?:[./]\d+)*", raw_number)
        yield Gazette(
            date=gazette_date,
            edition_number=edition_number.group() if edition_number else None,
            is_extra_edition="extra" in raw_number.lower(),
            power=self.power,
            file_urls=[pdf_url],
        )

    def parse(self, response):
        for row in response.css("#pesquisa tbody tr"):
            cells = row.css("td")
            if len(cells) < 5:
                continue

            raw_date = cells[0].xpath("normalize-space(.)").get()
            raw_number = cells[1].xpath("normalize-space(.)").get()
            edition_url = cells[-1].css("a::attr(href)").get()
            document_id = re.fullmatch(
                r"/diariooficial/(\d+)", urlparse(edition_url or "").path
            )
            if not document_id:
                self.logger.warning("Missing edition link in %s", response.url)
                continue

            document_id = document_id.group(1)
            if document_id in self.corrected_editions:
                continue

            try:
                gazette_date = datetime.strptime(raw_date, "%d/%m/%Y").date()
            except ValueError:
                self.logger.warning("Invalid publication date %r", raw_date)
                continue

            if self.start_date <= gazette_date <= self.end_date:
                yield self.edition_request(document_id, gazette_date, raw_number)

        next_page = response.css("#pesquisa a[rel=next]::attr(href)").get()
        if next_page:
            # The portal drops the submit button parameter in its pagination
            # links; without it, the unfiltered list is returned instead.
            next_url = add_or_replace_parameter(response.urljoin(next_page), "bt", "1")
            yield scrapy.Request(next_url)
