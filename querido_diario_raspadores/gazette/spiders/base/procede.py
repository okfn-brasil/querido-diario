import re
from datetime import datetime
from urllib.parse import urlsplit, urlunsplit

import scrapy
from scrapy.exceptions import NotConfigured

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider


class BaseProcedeSpider(BaseGazetteSpider):
    """
    Base spider for cities whose official gazette is published by Procede Bahia
    (https://procede.org, formerly https://www.procedebahia.com.br).

    The edition list lives at https://procede.org/ba/<city_slug>/diarios and is
    ordered from the newest to the oldest edition, ten per page (``&pg=N``).
    Each table row holds the edition number, the year (in roman numerals), the
    publication date (dd/mm/yyyy), a summary and a link to the PDF.

    Editions published before 2021-01-01 are kept on a different system, so city
    spiders should not set ``start_date`` earlier than that.
    """

    allowed_domains = ["procede.org", "procedebahia.com.br", "procede.api.br"]
    BASE_URL = "https://procede.org/ba/{city_slug}/diarios&tipo=dom&pg={page}"
    # The edition table still links PDFs on the old www.procedebahia.com.br host,
    # which redirects to procede.org and answers 404. The files are served by
    # procede.api.br under the same path.
    FILES_HOST = "procede.api.br"

    def __init__(self, *args, **kwargs):
        if not hasattr(self, "city_slug"):
            raise NotConfigured("Please set a value for `city_slug`")
        super().__init__(*args, **kwargs)

    async def start(self):
        yield self._page_request(1)

    def _page_request(self, page):
        return scrapy.Request(
            self.BASE_URL.format(city_slug=self.city_slug, page=page),
            cb_kwargs={"page": page},
        )

    def parse(self, response, page):
        rows = response.xpath("//table//tr[td]")
        reached_start = False

        for row in rows:
            row_text = " ".join(t.strip() for t in row.xpath(".//text()").getall())
            date_match = re.search(r"\b(\d{2}/\d{2}/\d{4})\b", row_text)
            pdf_href = row.xpath(".//a[contains(@href, '.pdf')]/@href").get()
            if not date_match or not pdf_href:
                continue

            gazette_date = datetime.strptime(date_match.group(1), "%d/%m/%Y").date()
            if gazette_date < self.start_date:
                reached_start = True
                continue
            if gazette_date > self.end_date:
                continue

            edition_number = row.xpath("normalize-space(./td[1])").re_first(r"\d+")
            yield Gazette(
                date=gazette_date,
                edition_number=edition_number or "",
                file_urls=[self._file_url(response.urljoin(pdf_href.strip()))],
                is_extra_edition=False,
                power="executive",
            )

        # Pages go from the newest to the oldest edition: keep paginating until
        # a page has no editions or reaches editions older than start_date.
        if rows and not reached_start:
            yield self._page_request(page + 1)

    def _file_url(self, url):
        parts = urlsplit(url.replace(" ", "%20"))
        return urlunsplit(("https", self.FILES_HOST, parts.path, parts.query, ""))
