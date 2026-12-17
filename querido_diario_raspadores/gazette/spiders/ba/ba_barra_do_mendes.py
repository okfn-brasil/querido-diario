from datetime import date

from gazette.spiders.base.procede import BaseProcedeSpider


class BaBarraDoMendesSpider(BaseProcedeSpider):
    TERRITORY_ID = "2903003"
    name = "ba_barra_do_mendes"
    entity = "camarabarradomendes"
    power = "legislative"
    start_date = date(2025, 2, 3)
