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

    async def start(self):
        yield self.list_request(page=1)

    def list_request(self, page):
        return Request(
            f"{self.BASE_URL}/GerenciamentoPdfs/listar-pdfs?pagina={page}"
            f"&tamanhoPagina={self.PAGE_SIZE}&status=Publicada",
            cb_kwargs={"page": page},
        )

    def parse(self, response, page):
        data = response.json()

        # A API lista as edições da mais recente para a mais antiga
        for item in data["itens"]:
            gazette_date = datetime.fromisoformat(item["dataPublicacao"]).date()
            if gazette_date > self.end_date:
                continue
            if gazette_date < self.start_date:
                return

            yield Gazette(
                date=gazette_date,
                edition_number=str(item["id"]),
                is_extra_edition=item["tipo"] == 1,
                file_urls=[f"{self.BASE_URL}/Publicacoes/{item['id']}/pdf-final"],
                power="executive_legislative",
            )

        if page < data["totalPaginas"]:
            yield self.list_request(page + 1)
