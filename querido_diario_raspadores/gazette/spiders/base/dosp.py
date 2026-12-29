import re
from base64 import b64encode
from datetime import datetime
from json import loads
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import scrapy
from scrapy.exceptions import NotConfigured

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider

PORTAL_EDITION_RE = re.compile(r"n[ºo°]\s*([0-9]+[A-Za-z]*)", re.IGNORECASE)
PORTAL_DATE_RE = re.compile(r"/(\d{4}-\d{2}-\d{2})/")
PORTAL_BR_DATE_RE = re.compile(r"(\d{2}/\d{2}/\d{4})")
LEGACY_API_RE = re.compile(r"urlapi\+'.js/(\d*)/'\+idsecao\+'")


class BaseDospSpider(BaseGazetteSpider):
    allowed_domains = ["imprensaoficialmunicipal.com.br", "dosp.com.br"]

    def __init__(self, *args, **kwargs):
        if not hasattr(self, "start_urls"):
            raise NotConfigured("Please set a value for `start_urls`")

        super(BaseDospSpider, self).__init__(*args, **kwargs)
        self.seen_portal_urls = set()

    def parse(self, response):
        legacy_match = LEGACY_API_RE.search(response.text)
        if legacy_match:
            api_url = (
                "https://dosp.com.br/api/index.php/dioe.js/" f"{legacy_match.group(1)}"
            )
            yield scrapy.Request(api_url, callback=self.parse_json)
            return

        if self.is_portal_layout(response):
            if not self.portal_url_is_filtered(response.url):
                yield scrapy.Request(
                    self.portal_listing_url(response.url),
                    callback=self.parse_portal,
                )
                return
            yield from self.parse_portal(response)
            return

        self.logger.error("Unrecognized DOSP layout at %s", response.url)

    def parse_json(self, response):
        # O endpoint pode devolver ``parseResponse(...)`` diretamente no corpo
        # ou dentro de um elemento ``p``. O primeiro é o formato atual.
        json_text = response.css("p::text").get() or response.text
        json_text = json_text.strip().removeprefix("parseResponse(").removesuffix(");")

        json_text = loads(json_text)

        for diarios in json_text["data"]:
            data = datetime.strptime(diarios["data"], "%Y-%m-%d").date()
            code_link = str(diarios["iddo"]).encode("ascii")
            code_link = b64encode(code_link).decode("ascii")

            if self.start_date <= data <= self.end_date:
                yield Gazette(
                    date=data,
                    edition_number=diarios["edicao_do"],
                    file_urls=[
                        f"https://dosp.com.br/exibe_do.php?i={code_link}.pdf",
                    ],
                    is_extra_edition=diarios["flag_extra"] > 0,
                    power="executive",
                )

    def parse_portal(self, response):
        for gazette in self.iter_portal_gazettes(response):
            file_url = gazette["file_urls"][0]
            if file_url in self.seen_portal_urls:
                continue
            self.seen_portal_urls.add(file_url)
            if self.start_date <= gazette["date"] <= self.end_date:
                yield gazette

        next_page = response.css("nav.paginas a[rel=next]::attr(href)").get()
        if next_page:
            next_url = self.portal_next_page_url(
                response.url, response.urljoin(next_page)
            )
            yield response.follow(next_url, callback=self.parse_portal)

    def iter_portal_gazettes(self, response):
        featured = response.css("section.cartao.destaque")
        if featured:
            gazette = self.gazette_from_portal_block(featured)
            if gazette:
                yield gazette

        for edition in response.css("article.cartao.edicao"):
            gazette = self.gazette_from_portal_block(edition)
            if gazette:
                yield gazette

    def gazette_from_portal_block(self, block):
        file_url = block.css("a.botao.cheio::attr(href)").get()
        title = " ".join(block.css("h2 ::text, h3 ::text").getall())
        if not file_url or not title:
            return None

        gazette_date = self.portal_gazette_date(block, file_url)
        edition_match = PORTAL_EDITION_RE.search(title)
        if not gazette_date or not edition_match:
            return None

        edition_number = edition_match.group(1)
        extra_label = " ".join(block.css(".etiqueta::text").getall()).lower()
        is_extra = "extra" in extra_label or bool(
            re.search(r"[A-Za-z]$", edition_number)
        )

        return Gazette(
            date=gazette_date,
            edition_number=edition_number,
            file_urls=[file_url],
            is_extra_edition=is_extra,
            power="executive",
        )

    def portal_gazette_date(self, block, file_url):
        hidden_text = " ".join(block.css("span.oculto::text, p::text").getall())
        br_date = PORTAL_BR_DATE_RE.search(hidden_text)
        if br_date:
            return datetime.strptime(br_date.group(1), "%d/%m/%Y").date()

        iso_date = PORTAL_DATE_RE.search(file_url)
        if iso_date:
            return datetime.strptime(iso_date.group(1), "%Y-%m-%d").date()
        return None

    def is_portal_layout(self, response):
        return bool(
            response.css("article.cartao.edicao, section.cartao.destaque")
            or "/portal/portal.js" in response.text
        )

    def portal_url_is_filtered(self, url):
        query = parse_qs(urlparse(url).query)
        return "de" in query and "ate" in query

    def portal_listing_url(self, url):
        parsed = urlparse(url)
        query = urlencode(
            {
                "de": self.start_date.isoformat(),
                "ate": self.end_date.isoformat(),
            }
        )
        return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", query, ""))

    def portal_next_page_url(self, current_url, next_url):
        current_query = parse_qs(urlparse(current_url).query)
        next_parsed = urlparse(next_url)
        next_query = parse_qs(next_parsed.query)
        if "de" in current_query and "de" not in next_query:
            next_query["de"] = current_query["de"]
        if "ate" in current_query and "ate" not in next_query:
            next_query["ate"] = current_query["ate"]

        flat_query = [
            (key, value) for key, values in next_query.items() for value in values
        ]
        return urlunparse(
            (
                next_parsed.scheme,
                next_parsed.netloc,
                next_parsed.path,
                "",
                urlencode(flat_query),
                "",
            )
        )
