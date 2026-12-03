from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode

from scrapy import Request

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider

# O Brasil não tem horário de verão desde 2019; o site entrega a data em UTC.
BRASILIA = timezone(timedelta(hours=-3))


class RsNovoHamburgoSpider(BaseGazetteSpider):
    TERRITORY_ID = "4313409"
    name = "rs_novo_hamburgo"
    allowed_domains = ["novohamburgo.rs.gov.br"]
    start_date = date(2026, 10, 26)

    BASE_URL = "https://novohamburgo.rs.gov.br/diario-oficial"

    async def start(self):
        # O filtro de data do site limita a paginação ao intervalo pedido.
        # O limite superior vai um dia além porque o filtro compara data e
        # hora; a checagem exata do intervalo é feita em parse_edition.
        field = "field_data_da_publicacao_value"
        params = {
            f"{field}[min]": self.start_date.isoformat(),
            f"{field}[max]": (self.end_date + timedelta(days=1)).isoformat(),
        }
        url = f"{self.BASE_URL}?{urlencode(params)}"
        yield Request(url, callback=self.parse)

    def parse(self, response):
        editions = response.css("article.node--view-mode-teaser h2 a::attr(href)")
        yield from response.follow_all(editions, callback=self.parse_edition)

        next_page = response.css("a[rel='next']::attr(href)").get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)

    def parse_edition(self, response):
        raw_datetime = response.css(
            ".field--name-field-data-da-publicacao time::attr(datetime)"
        ).get()
        if not raw_datetime:
            self.logger.warning(f"Edição sem data: {response.url}")
            return

        gazette_date = (
            datetime.fromisoformat(raw_datetime.replace("Z", "+00:00"))
            .astimezone(BRASILIA)
            .date()
        )
        if not self.start_date <= gazette_date <= self.end_date:
            return

        file_urls = [
            response.urljoin(href)
            for href in response.css(
                ".field--name-field-arquivo-pdf a::attr(href)"
            ).getall()
        ]
        if not file_urls:
            self.logger.warning(f"Edição sem arquivo PDF: {response.url}")
            return

        # o campo às vezes vem como "1273/2026"; fica só o número da edição
        edition_number = (
            response.css(
                ".field--name-field-numero-da-edicao .field__item::text"
            ).re_first(r"\d+")
            or ""
        )
        edition_type = (
            response.css(".field--name-field-tipo-de-edicao .field__item::text").get()
            or ""
        ).strip()

        yield Gazette(
            date=gazette_date,
            edition_number=edition_number,
            is_extra_edition=edition_type.lower() == "extra",
            file_urls=file_urls,
            power="executive",
        )
