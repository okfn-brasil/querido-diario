from datetime import date

from gazette.spiders.base.datalins import BaseDatalinsSpider


class ToRiachinhoSpider(BaseDatalinsSpider):
    name = "to_riachinho"
    TERRITORY_ID = "1718550"
    base_url = "https://riachinho.to.gov.br"
    start_date = date(2021, 1, 26)

    # The dates 01/02/2003 and 28/01/1900 in the portal do not match the PDFs.
    corrected_editions = {
        "721": (date(2024, 3, 1), "204"),
        "1322": (date(2026, 1, 27), "435"),
    }
