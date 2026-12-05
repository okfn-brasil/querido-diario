from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpDobradaSpider(BaseDospSpider):
    TERRITORY_ID = "3514007"
    name = "sp_dobrada"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/dobrada"]
    start_date = date(2016, 6, 3)
