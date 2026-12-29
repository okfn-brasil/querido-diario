from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpGuarantaSpider(BaseDospSpider):
    TERRITORY_ID = "3518107"
    name = "sp_guaranta"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/guaranta"]
    start_date = date(2017, 1, 23)
