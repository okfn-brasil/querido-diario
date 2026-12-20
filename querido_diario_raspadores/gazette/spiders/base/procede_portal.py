from datetime import date

import scrapy
from scrapy.exceptions import NotConfigured

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider
from gazette.utils.dates import monthly_sequence


class BaseProcedePortalSpider(BaseGazetteSpider):
    """
    Base spider for municipal portals built by Procede Bahia (https://procede.org),
    where the official gazette lives at ``https://<city domain>/diario-oficial/``.

    The page is rendered in the browser from a JSON endpoint on the same domain:
    ``/diario-oficial/dados/calendario/?ano=YYYY&mes=M`` returns
    ``{"dias": [{"data": "YYYY-MM-DD", "edicao": ..., "resumo": ...,
    "parte1": "<pdf url>", "parte2": "<pdf url of an extra part>"}, ...]}``.

    Editions published before these portals went live are kept on another system
    (``/diario-oficial/dados/config/`` lists it under ``link_diarios_anteriores``),
    so city spiders should set ``start_date`` to the first date the portal covers.
    """

    # The PDF gateway (procede.api.br/pdfGateway) answers 429 when files are
    # requested in parallel, so download them one at a time, with a pause.
    custom_settings = {
        "DOWNLOAD_FAIL_ON_DATALOSS": False,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "DOWNLOAD_DELAY": 2,
        "RETRY_TIMES": 5,
    }

    def __init__(self, *args, **kwargs):
        if not hasattr(self, "base_url"):
            raise NotConfigured("Please set a value for `base_url`")
        super().__init__(*args, **kwargs)

    async def start(self):
        for year, month in monthly_sequence(self.start_date, self.end_date):
            yield scrapy.Request(
                f"{self.base_url}/diario-oficial/dados/calendario/?ano={year}&mes={month}",
                headers={"Accept": "application/json"},
            )

    def parse(self, response):
        for day in response.json().get("dias") or []:
            gazette_date = date.fromisoformat(day["data"][:10])
            if not self.start_date <= gazette_date <= self.end_date:
                continue

            file_urls = [
                response.urljoin(url)
                for url in (day.get("parte1"), day.get("parte2"))
                if url
            ]
            if not file_urls:
                continue

            yield Gazette(
                date=gazette_date,
                edition_number=str(day.get("edicao") or ""),
                file_urls=file_urls,
                is_extra_edition=False,
                power="executive",
            )
