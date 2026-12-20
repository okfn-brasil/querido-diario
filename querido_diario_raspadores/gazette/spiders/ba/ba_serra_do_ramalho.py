from datetime import date

from gazette.spiders.base.procede_portal import BaseProcedePortalSpider


class BaSerraDoRamalhoSpider(BaseProcedePortalSpider):
    TERRITORY_ID = "2930154"
    name = "ba_serra_do_ramalho"
    allowed_domains = ["serradoramalho.ba.gov.br", "procede.api.br", "procede.org"]
    base_url = "https://serradoramalho.ba.gov.br"
    start_date = date(2021, 1, 1)
