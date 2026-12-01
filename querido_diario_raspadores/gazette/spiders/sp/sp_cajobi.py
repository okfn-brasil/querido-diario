from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCajobiSpider(BaseDospSpider):
    TERRITORY_ID = "3509304"
    name = "sp_cajobi"
    start_urls = ["https://imprensaoficialmunicipal.com.br/cajobi"]
    start_date = date(2013, 6, 10)
