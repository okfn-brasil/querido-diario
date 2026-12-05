from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCastilhoSpider(BaseDospSpider):
    TERRITORY_ID = "3511003"
    name = "sp_castilho"
    start_urls = ["https://www.imprensaoficialmunicipal.com.br/castilho"]
    start_date = date(2018, 7, 18)
