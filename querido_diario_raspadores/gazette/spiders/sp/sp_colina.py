from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpColinaSpider(BaseDospSpider):
    TERRITORY_ID = "3512001"
    name = "sp_colina"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/colina"]
    start_date = date(2022, 4, 19)
