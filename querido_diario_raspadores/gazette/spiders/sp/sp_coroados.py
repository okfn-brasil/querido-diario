from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCoroadosSpider(BaseDospSpider):
    TERRITORY_ID = "3512506"
    name = "sp_coroados"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/coroados"]
    start_date = date(2018, 2, 16)
