from datetime import date

from gazette.spiders.base.dionet import BaseDionetSpider


class EsAssociacaoMunicipiosSpider(BaseDionetSpider):
    TERRITORY_ID = "3200000"
    name = "es_associacao_municipios"
    start_date = date(2021, 3, 1)
    # O DOM/ES reúne atos de prefeituras e de câmaras municipais.
    power = "executive_legislative"

    BASE_URL = "https://ioes.dio.es.gov.br"
    url_subtheme = "?subtheme=dom"
