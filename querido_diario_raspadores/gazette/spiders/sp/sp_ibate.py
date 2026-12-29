from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpIbateSpider(BaseDospSpider):
    TERRITORY_ID = "3519303"
    name = "sp_ibate"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/ibate"]
    start_date = date(2022, 11, 1)
