from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCardosoSpider(BaseDospSpider):
    TERRITORY_ID = "3510708"
    name = "sp_cardoso"
    start_urls = ["https://imprensaoficialmunicipal.com.br/cardoso"]
    start_date = date(2019, 5, 8)
