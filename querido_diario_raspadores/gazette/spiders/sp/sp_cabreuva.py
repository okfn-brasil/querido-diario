from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCabreuvaSpider(BaseDospSpider):
    TERRITORY_ID = "3508405"
    name = "sp_cabreuva"
    start_urls = ["https://imprensaoficialmunicipal.com.br/cabreuva"]
    start_date = date(2021, 12, 16)
