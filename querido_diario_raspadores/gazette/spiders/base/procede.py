from datetime import date

import scrapy
from scrapy.exceptions import NotConfigured
from w3lib.url import safe_url_string

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider
from gazette.utils.dates import monthly_sequence


class BaseProcedeSpider(BaseGazetteSpider):
    """
    Base spider for municipalities and chambers using the Procede platform
    (https://procede.org / https://apipref.procede.api.br).

    Attributes
    ----------
    entity : str
        Tenant/entity slug used by the Procede API (matches the `tenant` cookie
        set by the portal, e.g. "camarabarradomendes", "irece", "lapao").
    power : str
        Branch of government ("executive", "legislative", or
        "executive_legislative").
    """

    # procede.api.br/pdfGateway enforces a 10 req/min rate limit (X-RateLimit-Limit: 10).
    custom_settings = {
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "DOWNLOAD_DELAY": 6.5,
        "RETRY_TIMES": 5,
    }

    allowed_domains = ["procede.api.br", "procede.org"]
    api_url = "https://apipref.procede.api.br/portal/diario-oficial"

    def __init__(self, *args, **kwargs):
        if not hasattr(self, "entity"):
            raise NotConfigured("Please set a value for `entity`")
        if not hasattr(self, "power"):
            raise NotConfigured("Please set a value for `power`")

        super().__init__(*args, **kwargs)

    async def start(self):
        for month_year in monthly_sequence(self.start_date, self.end_date):
            yield scrapy.Request(
                f"{self.api_url}/{self.entity}/calendario"
                f"?ano={month_year.year}&mes={month_year.month}",
                callback=self.parse,
            )

    def parse(self, response):
        payload = response.json()

        for edition in payload.get("dias", []):
            raw_date = edition.get("data")
            if not raw_date:
                continue

            gazette_date = date.fromisoformat(raw_date)
            if not (self.start_date <= gazette_date <= self.end_date):
                continue

            raw_edition = edition.get("edicao")
            edition_number = str(raw_edition) if raw_edition is not None else ""

            if parte1 := edition.get("parte1"):
                yield Gazette(
                    date=gazette_date,
                    edition_number=edition_number,
                    file_urls=[safe_url_string(parte1)],
                    is_extra_edition=False,
                    power=self.power,
                )

            if parte2 := edition.get("parte2"):
                yield Gazette(
                    date=gazette_date,
                    edition_number=edition_number,
                    file_urls=[safe_url_string(parte2)],
                    is_extra_edition=True,
                    power=self.power,
                )
