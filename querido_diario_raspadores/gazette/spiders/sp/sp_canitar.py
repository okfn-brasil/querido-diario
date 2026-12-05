from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCanitarSpider(BaseDospSpider):
    TERRITORY_ID = "3510153"
    name = "sp_canitar"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/canitar"]
    start_date = date(2018, 9, 28)
