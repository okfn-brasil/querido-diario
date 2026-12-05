from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpColombiaSpider(BaseDospSpider):
    TERRITORY_ID = "3512100"
    name = "sp_colombia"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/colombia"]
    start_date = date(2017, 1, 12)
