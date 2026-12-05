from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCatiguaSpider(BaseDospSpider):
    TERRITORY_ID = "3511201"
    name = "sp_catigua"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/catigua"]
    start_date = date(2021, 4, 16)
