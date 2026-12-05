from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCruzaliaSpider(BaseDospSpider):
    TERRITORY_ID = "3513306"
    name = "sp_cruzalia"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/cruzalia"]
    start_date = date(2019, 3, 14)
