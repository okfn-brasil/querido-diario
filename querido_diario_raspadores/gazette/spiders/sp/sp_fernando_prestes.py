from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpFernandoPrestesSpider(BaseDospSpider):
    TERRITORY_ID = "3515608"
    name = "sp_fernando_prestes"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/fernando_prestes"]
    start_date = date(2013, 10, 22)
