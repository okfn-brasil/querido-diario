from datetime import date

from gazette.spiders.base.procede import BaseProcedeSpider


class BaSerraDoRamalhoSpider(BaseProcedeSpider):
    TERRITORY_ID = "2930154"
    name = "ba_serra_do_ramalho"
    city_slug = "serradoramalho"
    start_date = date(2021, 1, 1)
