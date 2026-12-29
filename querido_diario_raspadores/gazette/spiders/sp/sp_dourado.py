from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpDouradoSpider(BaseDospSpider):
    TERRITORY_ID = "3514304"
    name = "sp_dourado"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/dourado"]
    start_date = date(2017, 10, 17)
