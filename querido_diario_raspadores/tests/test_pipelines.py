from datetime import date
from types import SimpleNamespace

import pytest
from scrapy import Request, Spider
from scrapy.exceptions import DropItem
from scrapy.http import Response
from scrapy.pipelines.files import FileException, FilesPipeline
from scrapy.utils.reactor import install_reactor
from scrapy.utils.test import get_crawler

from gazette.pipelines import (
    ApiPipeline,
    DefaultValuesPipeline,
    GazetteDateFilteringPipeline,
    QueridoDiarioFilesPipeline,
    SQLDatabasePipeline,
)
from gazette.spiders.sp.sp_sao_jose_dos_campos import SpSaoJoseDosCamposSpider


def test_date_filtering_pipeline_uses_spider_from_crawler():
    spider = SimpleNamespace(start_date=date(2026, 1, 2))
    pipeline = GazetteDateFilteringPipeline.from_crawler(SimpleNamespace(spider=spider))
    accepted_item = {"date": date(2026, 1, 2)}

    assert pipeline.process_item(accepted_item) is accepted_item

    with pytest.raises(DropItem):
        pipeline.process_item({"date": date(2026, 1, 1)})


def test_default_values_pipeline_uses_spider_from_crawler():
    crawler = SimpleNamespace(spider=SimpleNamespace(TERRITORY_ID="1234567"))
    pipeline = DefaultValuesPipeline.from_crawler(crawler)
    item = {"date": date(2026, 1, 1)}

    result = pipeline.process_item(item)

    assert result["territory_id"] == "1234567"
    assert result["date"] == "2026-01-01"
    assert result["scraped_at"].endswith("Z")


def test_api_pipeline_is_noop_without_api_configuration():
    crawler = SimpleNamespace(settings={}, spider=SimpleNamespace())
    pipeline = ApiPipeline.from_crawler(crawler)
    item = {"date": "2026-01-01"}

    pipeline.open_spider()

    assert pipeline.process_item(item) is item


def test_database_pipeline_is_noop_without_database_configuration():
    crawler = SimpleNamespace(settings={}, spider=SimpleNamespace())
    pipeline = SQLDatabasePipeline.from_crawler(crawler)
    item = {"date": "2026-01-01"}

    pipeline.open_spider()

    assert pipeline.process_item(item) is item


@pytest.mark.parametrize(
    ("spider", "body", "accepted"),
    [
        (
            SpSaoJoseDosCamposSpider(),
            b"<!DOCTYPE html><title>Diario Oficial</title>",
            False,
        ),
        (SpSaoJoseDosCamposSpider(), b"%PDF-1.5\n", True),
        (
            Spider(name="html_gazettes"),
            b"<html><body>Diario Oficial</body></html>",
            True,
        ),
    ],
)
def test_pdf_validation_is_only_enabled_for_sao_jose_dos_campos(
    spider, body, accepted, monkeypatch
):
    pipeline = object.__new__(QueridoDiarioFilesPipeline)
    pipeline.s3_client = None
    request = Request("https://example.com/edition")
    response = Response(request.url, body=body)
    saved = []

    def save_file(self, response, request, info, *, item=None):
        saved.append(response.body)
        return "edition"

    monkeypatch.setattr(FilesPipeline, "file_downloaded", save_file)
    info = SimpleNamespace(spider=spider)
    if accepted:
        assert pipeline.file_downloaded(response, request, info) == "edition"
        assert saved == [body]
    else:
        with pytest.raises(FileException, match="Expected a PDF"):
            pipeline.file_downloaded(response, request, info)
        assert saved == []


def test_files_pipeline_can_be_created_from_crawler(tmp_path):
    install_reactor("twisted.internet.asyncioreactor.AsyncioSelectorReactor")
    crawler = get_crawler(
        Spider,
        settings_dict={
            "FILES_STORE": str(tmp_path),
            "FILES_REQUESTS_FIELD": "custom_file_requests",
        },
    )

    pipeline = QueridoDiarioFilesPipeline.from_crawler(crawler)

    assert pipeline.files_requests_field == "custom_file_requests"
    assert pipeline.secondary_bucket == ""
    assert pipeline.s3_client is None


def test_files_pipeline_allows_file_urls_from_external_domains(tmp_path):
    crawler = get_crawler(
        Spider,
        settings_dict={"FILES_STORE": str(tmp_path)},
    )
    pipeline = QueridoDiarioFilesPipeline.from_crawler(crawler)
    spider = Spider(name="test", allowed_domains=["example.com"])

    requests = list(
        pipeline.get_media_requests(
            {"file_urls": ["https://files.example.net/gazette.pdf"]},
            SimpleNamespace(spider=spider),
        )
    )

    assert len(requests) == 1
    assert requests[0].meta["allow_offsite"] is True


def test_files_pipeline_allows_file_requests_without_losing_metadata(tmp_path):
    crawler = get_crawler(
        Spider,
        settings_dict={"FILES_STORE": str(tmp_path)},
    )
    pipeline = QueridoDiarioFilesPipeline.from_crawler(crawler)
    spider = Spider(name="test", allowed_domains=["example.com"])
    file_request = Request(
        "https://files.example.net/gazette.pdf",
        meta={"document_id": "123"},
    )

    requests = list(
        pipeline.get_media_requests(
            {"file_requests": [file_request]},
            SimpleNamespace(spider=spider),
        )
    )

    assert len(requests) == 1
    assert requests[0].meta == {
        "document_id": "123",
        "allow_offsite": True,
    }
    assert "allow_offsite" not in file_request.meta
