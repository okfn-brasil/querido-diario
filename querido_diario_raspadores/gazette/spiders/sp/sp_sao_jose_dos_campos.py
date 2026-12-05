from datetime import date

from gazette.spiders.base.dionet import BaseDionetSpider


class SpSaoJoseDosCamposSpider(BaseDionetSpider):
    TERRITORY_ID = "3549904"
    name = "sp_sao_jose_dos_campos"
    start_date = date(2015, 8, 7)

    BASE_URL = "https://diariodomunicipio.sjc.sp.gov.br"
    # This portal can return an HTML error page with HTTP 200 for an edition.
    require_pdf_downloads = True
