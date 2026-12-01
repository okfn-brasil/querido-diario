from datetime import date

from gazette.spiders.base.dosp import BaseDospSpider


class SpCandidoMotaSpider(BaseDospSpider):
    TERRITORY_ID = "3510005"
    name = "sp_candido_mota"
    start_urls = ["https://imprensaoficialmunicipal.com.br/candido_mota"]
    start_date = date(2023, 6, 21)
