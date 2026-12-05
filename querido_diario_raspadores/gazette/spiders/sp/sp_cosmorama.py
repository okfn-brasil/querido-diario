from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCosmoramaSpider(BaseDospSpider):
    TERRITORY_ID = "3512902"
    name = "sp_cosmorama"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/cosmorama"]
    start_date = date(2015, 4, 9)
