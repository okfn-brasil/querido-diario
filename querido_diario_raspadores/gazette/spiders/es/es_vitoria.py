from datetime import date
from datetime import datetime as dt

from scrapy import FormRequest, Request

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider
from gazette.utils.dates import monthly_sequence


class EsVitoriaSpider(BaseGazetteSpider):
    name = "es_vitoria"
    TERRITORY_ID = "3205309"
    allowed_domains = ["diariooficial.vitoria.es.gov.br"]
    start_date = date(2014, 7, 21)

    custom_settings = {
        "DOWNLOAD_DELAY": 0.3,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
    }

    FORM_PARAM_YEAR = "ctl00$conteudo$ucPesquisarDiarioOficial$ddlAno"
    FORM_PARAM_MONTH = "ctl00$conteudo$ucPesquisarDiarioOficial$ddlMes"
    FORM_PARAM_PAGINATION = "ctl00$conteudo$ucPesquisarDiarioOficial$grdArquivos"

    async def start(self):
        # O site guarda na sessão a lista que está sendo paginada. Ela é criada ao
        # abrir a página ou ao trocar o mês, e a página já abre no mês atual. Numa
        # sessão que não abriu a página, escolher o mês atual não troca nada, e a
        # segunda página da lista volta vazia, sem erro. Por isso cada mês abre a
        # página na própria sessão (cookiejar).
        # Meses do mesmo ano fazem pedidos iguais em sessões diferentes, e o filtro
        # de duplicadas os descartaria. Daí o dont_filter.
        for month_date in monthly_sequence(self.start_date, self.end_date):
            yield Request(
                "https://diariooficial.vitoria.es.gov.br/",
                callback=self.make_year_request,
                cb_kwargs={"month_date": month_date},
                meta={"cookiejar": (month_date.year, month_date.month)},
                dont_filter=True,
            )

    def make_year_request(self, response, month_date):
        formdata = {
            self.FORM_PARAM_YEAR: str(month_date.year),
            "__EVENTTARGET": self.FORM_PARAM_YEAR,
            "__EVENTARGUMENT": "",
        }

        yield FormRequest.from_response(
            response,
            formdata=formdata,
            callback=self.make_month_request,
            cb_kwargs={"month_date": month_date},
            meta={"cookiejar": response.meta.get("cookiejar")},
            dont_filter=True,
        )

    def make_month_request(self, response, month_date):
        formdata = {
            self.FORM_PARAM_MONTH: str(month_date.month),
            "__EVENTTARGET": self.FORM_PARAM_MONTH,
        }

        yield FormRequest.from_response(
            response,
            formdata=formdata,
            callback=self.parse_editions_list,
            meta={"cookiejar": response.meta.get("cookiejar")},
        )

    def parse_editions_list(self, response, current_page=1):
        for row in response.xpath("//tbody//td/a[1]"):
            raw_date = row.css("span::text")[0].get().split()[-1]
            gazette_date = dt.strptime(raw_date, "%d/%m/%Y").date()

            if self.start_date <= gazette_date <= self.end_date:
                url = response.urljoin(row.css("a").attrib["href"])

                yield Gazette(
                    date=gazette_date,
                    edition_number="",
                    is_extra_edition=False,
                    file_urls=[url],
                    power="executive",
                )

        if "pagination" in response.text:
            if response.css(".pagination li")[-1].css("a::text").get():
                next_page = current_page + 1

                formdata = {
                    "__EVENTTARGET": self.FORM_PARAM_PAGINATION,
                    "__EVENTARGUMENT": f"Page${next_page}",
                }

                yield FormRequest.from_response(
                    response,
                    formdata=formdata,
                    callback=self.parse_editions_list,
                    cb_kwargs={"current_page": next_page},
                    meta={"cookiejar": response.meta.get("cookiejar")},
                )
