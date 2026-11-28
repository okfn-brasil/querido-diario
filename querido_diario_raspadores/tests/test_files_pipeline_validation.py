"""Regression tests for files saved in place of the expected gazette (#1483).

Every response body used here is a small *synthetic* fixture written for these
tests: they mimic the kinds of pages reported in #1483 (Cloudflare challenge,
"502 Proxy Error", login page, portal home page) but are not copies of real
files. No test performs network requests.
"""

from pathlib import Path

import pytest
from scrapy import Spider
from scrapy.http import HtmlResponse, Request, Response
from scrapy.pipelines.files import FileException
from scrapy.pipelines.media import MediaPipeline
from scrapy.utils.reactor import install_reactor
from scrapy.utils.test import get_crawler
from twisted.python.failure import Failure

from gazette.pipelines import QueridoDiarioFilesPipeline

VALID_PDF = b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
VALID_DOCX = b"PK\x03\x04\x14\x00\x06\x00" + b"\x00" * 64

LEGIT_HTML_GAZETTE = (
    "<!DOCTYPE html><html><head><title>Diário Oficial - Edição 1234</title>"
    "</head><body><h1>Diário Oficial do Município</h1>"
    "<p>DECRETO Nº 10/2024. Dispõe sobre o horário de funcionamento.</p>"
    "</body></html>"
).encode()
LEGIT_HTML_MENTIONING_CLOUDFLARE_AND_CAPTCHA = (
    "<html><body><h1>Diário Oficial</h1>"
    "<p>EXTRATO DE CONTRATO. Objeto: serviços de CDN Cloudflare e solução de "
    "CAPTCHA para o portal da Prefeitura.</p></body></html>"
).encode()
LEGIT_HTML_MENTIONING_ERROR_AND_ACCESS_DENIED = (
    "<html><body><h1>Diário Oficial</h1>"
    "<p>ERRATA: onde se lê 'acesso negado', leia-se 'acesso autorizado'. "
    "Corrige erro material da Portaria nº 5/2024.</p></body></html>"
).encode()

CLOUDFLARE_CHALLENGE_PAGE = (
    b"<!DOCTYPE html><html><head><title>Just a moment...</title></head><body>"
    b'<div class="cf-turnstile"></div>'
    b'<script src="https://challenges.cloudflare.com/turnstile/v0/api.js">'
    b"</script></body></html>"
)
GENERIC_SECURITY_CHALLENGE_PAGE = (
    b"<html><head><title>Security check</title></head><body>"
    b'<form action="/verify"><div class="g-recaptcha"></div></form>'
    b"</body></html>"
)
PROXY_ERROR_PAGE = (
    b'<!DOCTYPE HTML PUBLIC "-//IETF//DTD HTML 2.0//EN">\n'
    b"<html><head><title>502 Proxy Error</title></head><body>"
    b"<h1>Proxy Error</h1></body></html>"
)
LOGIN_PAGE = (
    b"\n\n  <html><head><title>Login</title></head><body>"
    b'<form method="post"><input type="password" name="senha"></form>'
    b"</body></html>"
)
PORTAL_HOME_PAGE = (
    b"\xef\xbb\xbf<!doctype html><html><head><title>Prefeitura Municipal</title>"
    b"</head><body>Bem-vindo ao portal</body></html>"
)

install_reactor("twisted.internet.asyncioreactor.AsyncioSelectorReactor")

ITEM = {"territory_id": "2607901", "date": "2024-01-02"}


@pytest.fixture
def pipeline(tmp_path):
    crawler = get_crawler(Spider, settings_dict={"FILES_STORE": str(tmp_path)})
    crawler.spider = crawler._create_spider("test")
    return QueridoDiarioFilesPipeline.from_crawler(crawler)


@pytest.fixture
def info(pipeline):
    return MediaPipeline.SpiderInfo(pipeline.crawler.spider)


def make_response(url, body, content_type=None, status=200):
    headers = {"Content-Type": content_type} if content_type else {}
    response_class = HtmlResponse if content_type == "text/html" else Response
    return response_class(
        url=url, body=body, headers=headers, status=status, request=Request(url)
    )


def download(pipeline, info, response):
    return pipeline.media_downloaded(response, response.request, info, item=dict(ITEM))


def stored_files(tmp_path):
    return [path for path in Path(tmp_path).rglob("*") if path.is_file()]


@pytest.mark.parametrize(
    "url, body, content_type",
    [
        pytest.param(
            "https://example.org/diario/2024-01-02.pdf",
            VALID_PDF,
            "application/pdf",
            id="valid-pdf-with-pdf-content-type",
        ),
        pytest.param(
            "https://example.org/arquivos_download.php?id=1",
            VALID_PDF,
            "application/octet-stream",
            id="valid-pdf-with-generic-content-type",
        ),
        pytest.param(
            "https://example.org/diario/2024-01-02.pdf",
            VALID_PDF,
            "text/html",
            id="valid-pdf-with-wrong-html-content-type",
        ),
        pytest.param(
            "https://diariooficial.example.org/edicao-1234/",
            LEGIT_HTML_GAZETTE,
            "text/html",
            id="legit-html-gazette",
        ),
        pytest.param(
            "https://diariooficial.example.org/edicao-1235/",
            LEGIT_HTML_MENTIONING_CLOUDFLARE_AND_CAPTCHA,
            "text/html",
            id="legit-html-mentioning-cloudflare-and-captcha",
        ),
        pytest.param(
            "https://diariooficial.example.org/edicao-1236/",
            LEGIT_HTML_MENTIONING_ERROR_AND_ACCESS_DENIED,
            "text/html",
            id="legit-html-mentioning-error-and-access-denied",
        ),
        pytest.param(
            "https://example.org/diario/2024-01-02.docx",
            VALID_DOCX,
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document",
            id="other-supported-format-docx",
        ),
        pytest.param(
            "https://example.org/arquivos_download.php?id=2",
            PORTAL_HOME_PAGE,
            "text/html",
            id="html-of-undetermined-validity-without-pdf-claim",
        ),
    ],
)
def test_accepts_and_stores_documents(
    pipeline, info, tmp_path, url, body, content_type
):
    response = make_response(url, body, content_type)

    result = download(pipeline, info, response)

    assert result["url"] == url
    assert result["status"] == "downloaded"
    stored_path = Path(tmp_path, result["path"])
    assert stored_path.read_bytes() == body


@pytest.mark.parametrize(
    "url, body, content_type",
    [
        pytest.param(
            "https://example.org/diario/2024-01-02.pdf",
            CLOUDFLARE_CHALLENGE_PAGE,
            "text/html",
            id="cloudflare-challenge-at-pdf-url",
        ),
        pytest.param(
            "https://example.org/diario/2024-01-02.pdf",
            GENERIC_SECURITY_CHALLENGE_PAGE,
            "text/html",
            id="security-challenge-at-pdf-url",
        ),
        pytest.param(
            "https://example.org/diario/2024-01-02.pdf",
            PROXY_ERROR_PAGE,
            "text/html",
            id="error-page-with-status-200-at-pdf-url",
        ),
        pytest.param(
            "https://example.org/download?id=3",
            LOGIN_PAGE,
            "application/pdf",
            id="login-page-declared-as-pdf",
        ),
        pytest.param(
            "https://example.org/DIARIO/2024-01-02.PDF",
            PORTAL_HOME_PAGE,
            None,
            id="pdf-url-returning-portal-home-page-without-content-type",
        ),
        pytest.param(
            "https://example.org/download?id=4",
            CLOUDFLARE_CHALLENGE_PAGE,
            "application/pdf; charset=binary",
            id="pdf-content-type-with-block-page-body",
        ),
    ],
)
def test_rejects_html_received_instead_of_pdf(
    pipeline, info, tmp_path, url, body, content_type
):
    response = make_response(url, body, content_type)

    with pytest.raises(FileException):
        download(pipeline, info, response)

    assert stored_files(tmp_path) == []
    assert pipeline.crawler.stats.get_value("file_validation/html_instead_of_pdf") == 1


def test_rejects_empty_response_as_before(pipeline, info, tmp_path):
    response = make_response("https://example.org/diario.pdf", b"", "application/pdf")

    with pytest.raises(FileException, match="empty-content"):
        download(pipeline, info, response)

    assert stored_files(tmp_path) == []


@pytest.mark.parametrize("status", [403, 404])
def test_keeps_failing_unsuccessful_http_status_as_before(
    pipeline, info, tmp_path, status
):
    response = make_response(
        "https://example.org/diario.pdf", CLOUDFLARE_CHALLENGE_PAGE, "text/html", status
    )

    with pytest.raises(FileException, match="download-error"):
        download(pipeline, info, response)

    assert stored_files(tmp_path) == []


def test_item_keeps_only_valid_files_when_some_are_rejected(pipeline, info, tmp_path):
    responses = [
        make_response("https://example.org/a.pdf", VALID_PDF, "application/pdf"),
        make_response("https://example.org/b.pdf", PROXY_ERROR_PAGE, "text/html"),
    ]
    results = []
    for response in responses:
        try:
            results.append((True, download(pipeline, info, response)))
        except FileException:
            results.append((False, Failure()))

    item = pipeline.item_completed(results, dict(ITEM, file_urls=[]), info)

    assert [file_info["url"] for file_info in item["files"]] == [
        "https://example.org/a.pdf"
    ]
    assert [path.read_bytes() for path in stored_files(tmp_path)] == [VALID_PDF]
