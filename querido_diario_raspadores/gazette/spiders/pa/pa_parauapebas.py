from datetime import date, datetime

from scrapy import Request

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider


class PaParauapebasSpider(BaseGazetteSpider):
    TERRITORY_ID = "1505536"
    name = "pa_parauapebas"
    allowed_domains = ["diario.parauapebas.pa.gov.br"]
    start_date = date(2021, 10, 15)

    BASE_URL = "https://diario.parauapebas.pa.gov.br/api"
    PAGE_SIZE = 100
    EXTRA_EDITION_TYPE = 1

    async def start(self):
        yield self.editions_page_request(page=1)

    def editions_page_request(self, page):
        return Request(
            f"{self.BASE_URL}/GerenciamentoPdfs/listar-pdfs?pagina={page}"
            f"&tamanhoPagina={self.PAGE_SIZE}&status=Publicada",
            cb_kwargs={"page": page},
        )

    def parse(self, response, page):
        editions_page = response.json()

        # Editions are listed from the newest to the oldest, so the first one
        # older than start_date means there is nothing left to collect
        for edition in editions_page["itens"]:
            gazette_date = datetime.fromisoformat(edition["dataPublicacao"]).date()
            if gazette_date > self.end_date:
                continue
            if gazette_date < self.start_date:
                return

            edition_number = str(edition["id"])
            yield Gazette(
                date=gazette_date,
                edition_number=edition_number,
                is_extra_edition=edition["tipo"] == self.EXTRA_EDITION_TYPE,
                file_urls=[f"{self.BASE_URL}/Publicacoes/{edition_number}/pdf-final"],
                power="executive_legislative",
            )

        if page < editions_page["totalPaginas"]:
            yield self.editions_page_request(page + 1)
