from datetime import date

from gazette.spiders.base.datalins import BaseDatalinsSpider


class ToCachoeirinhaSpider(BaseDatalinsSpider):
    name = "to_cachoeirinha"
    TERRITORY_ID = "1703826"
    base_url = "https://cachoeirinha.to.gov.br"
    start_date = date(2020, 3, 4)

    # The portal lists edition 012 as 27/02/2020, but its PDF says 27/05/2020.
    corrected_editions = {"85": (date(2020, 5, 27), "012")}
