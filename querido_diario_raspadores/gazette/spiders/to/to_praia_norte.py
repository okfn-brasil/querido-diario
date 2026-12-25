from datetime import date

from gazette.spiders.base.datalins import BaseDatalinsSpider


class ToPraiaNorteSpider(BaseDatalinsSpider):
    name = "to_praia_norte"
    TERRITORY_ID = "1718303"
    base_url = "https://praianorte.to.gov.br"
    start_date = date(2021, 9, 10)
