from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCaiabuSpider(BaseDospSpider):
    TERRITORY_ID = "3508900"
    name = "sp_caiabu"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/caiabu"]
    start_date = date(2018, 11, 13)
