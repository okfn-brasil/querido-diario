import re
from datetime import date, datetime

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider


class SpSaoVicenteSpider(BaseGazetteSpider):
    TERRITORY_ID = "3551009"
    name = "sp_sao_vicente"
    allowed_domains = ["saovicente.sp.gov.br"]
    start_urls = ["https://www.saovicente.sp.gov.br/transparencia/bom"]
    # Editions 1 to 439 (2022-02-21 to 2024-12-05) are not listed on this page
    start_date = date(2024, 12, 10)

    EDITION_RE = re.compile(r"Edição\s+(\d+)", re.IGNORECASE)
    DATE_RE = re.compile(r"(\d{2}/\d{2}/\d{4})")
    EXTRA_RE = re.compile(r"extra|suplementar", re.IGNORECASE)
    # Max difference in days between the date in the title and the last
    # modification date before the title is considered a typo
    MAX_DATE_DIFF = 30

    def parse(self, response):
        found_recent_gazette = False

        for entry in response.css("article.entry"):
            link = entry.css(".summary a")
            title = " ".join(link.css("::text").getall()).strip()
            edition = self.EDITION_RE.search(title)
            if not edition:
                continue

            gazette_date = self._get_date(title, entry)
            if gazette_date is None:
                self.logger.warning(f"Unable to find date for {title}")
                continue

            if gazette_date >= self.start_date:
                found_recent_gazette = True
            if not self.start_date <= gazette_date <= self.end_date:
                continue

            href = link.attrib["href"]
            if "contenttype-file" not in link.attrib.get("class", ""):
                self.logger.warning(f"Skipping {title}: not a file ({href})")
                continue

            yield Gazette(
                date=gazette_date,
                edition_number=edition.group(1),
                is_extra_edition=bool(self.EXTRA_RE.search(title)),
                power="executive_legislative",
                file_urls=[href.removesuffix("/view")],
            )

        next_page = response.xpath(
            "//nav[contains(@class, 'br-pagination')]"
            "//a[i[contains(@class, 'fa-angle-right')]]/@href"
        ).get()
        if next_page and found_recent_gazette:
            yield response.follow(next_page)

    def _get_date(self, title, entry):
        title_date = self._parse_date(title)
        modified_date = self._parse_date(
            " ".join(entry.css(".documentByLine ::text").getall())
        )

        if title_date is None:
            return modified_date
        if modified_date and abs(modified_date - title_date).days > self.MAX_DATE_DIFF:
            self.logger.warning(
                f"Date in title of {title} looks wrong: "
                f"using last modification date {modified_date}"
            )
            return modified_date
        return title_date

    def _parse_date(self, text):
        match = self.DATE_RE.search(text)
        if match:
            return datetime.strptime(match.group(1), "%d/%m/%Y").date()
