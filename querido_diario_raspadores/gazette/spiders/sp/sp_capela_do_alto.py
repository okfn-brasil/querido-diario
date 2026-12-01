from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCapelaDoAltoSpider(BaseDospSpider):
    TERRITORY_ID = "3510302"
    name = "sp_capela_do_alto"
    start_urls = ["https://imprensaoficialmunicipal.com.br/capela_do_alto"]
    start_date = date(2018, 9, 28)
