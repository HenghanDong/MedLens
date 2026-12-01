"""Independent adversarial ingestion tests; all document contents are fictional."""
import asyncio
import io
import subprocess
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

import backend.main as api
from backend.extraction import extract, read_pdf, MAX_BYTES
from backend.models import SourceDocument


@pytest.fixture(autouse=True)
def independent_request_budget(monkeypatch):
    monkeypatch.setenv('EXTRACTOR_PROVIDER', 'mock')
    monkeypatch.setenv('MEDLENS_ALLOW_PAID_INFERENCE', 'false')
    with api._rate_lock:
        api._rate.clear()
    yield
    with api._rate_lock:
        api._rate.clear()


def pdf_bytes(text=None, pages=1, password=None):
    writer = PdfWriter()
    for _ in range(pages):
        page = writer.add_blank_page(width=612, height=792)
        if text:
            font = DictionaryObject({NameObject('/Type'):NameObject('/Font'),
                NameObject('/Subtype'):NameObject('/Type1'), NameObject('/BaseFont'):NameObject('/Helvetica')})
            page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):
                DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
            stream = DecodedStreamObject()
            safe = text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
            stream.set_data(f'BT /F1 12 Tf 30 700 Td ({safe}) Tj ET'.encode('ascii'))
            page[NameObject('/Contents')] = writer._add_object(stream)
    if password:
        writer.encrypt(password)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_malformed_pdf_is_not_reflected_in_error():
    marker = 'PRIVATE-DOCUMENT-TEST-MARKER'
    result = TestClient(api.app).post('/api/extract',
        files={'file':('document.pdf', b'%PDF-' + marker.encode(), 'application/pdf')})
    assert result.status_code == 422
    assert marker not in result.text
    assert 'safely read' in result.text


@pytest.mark.parametrize('data', [b'hello\x00Metformin', b'hello\x01world', b'\xff\xfe\x00\x00'])
def test_text_extension_does_not_admit_binary_bytes(data):
    result = TestClient(api.app).post('/api/extract', files={'file':('label.txt', data, 'text/plain')})
    assert result.status_code == 422


def test_gif_bytes_with_png_extension_are_rejected_before_provider(monkeypatch):
    output = io.BytesIO()
    Image.new('RGB', (600, 600), 'white').save(output, format='GIF')
    class Forbidden:
        provider_name = 'mock'
        async def extract(self, *args):
            raise AssertionError('Unsupported image format reached provider')
    monkeypatch.setattr('backend.extraction.get_extractor', lambda: Forbidden())
    with pytest.raises(ValueError, match='image contents'):
        asyncio.run(extract(SourceDocument(source_id='gif'), output.getvalue(), 'label.png'))


def test_extension_allowlist_is_enforced_even_for_valid_pixels():
    output = io.BytesIO()
    Image.new('RGB', (600, 600), 'white').save(output, format='PNG')
    with pytest.raises(ValueError, match='supported'):
        asyncio.run(extract(SourceDocument(source_id='html'), output.getvalue(), 'label.html'))


def test_pdf_wall_timeout_returns_generic_error_and_enforces_child_deadline(monkeypatch):
    def timed_out(args, **kwargs):
        assert args[-1] == 'backend.pdf_worker'
        assert kwargs['timeout'] == 10
        assert kwargs['stderr'] == subprocess.DEVNULL
        raise subprocess.TimeoutExpired(args, 10, output=b'PRIVATE-CHILD-OUTPUT')
    monkeypatch.setattr('backend.extraction.subprocess.run', timed_out)
    with pytest.raises(ValueError, match='safe limits') as error:
        read_pdf(b'%PDF-FAKE')
    assert 'PRIVATE' not in str(error.value)


def test_pdf_parser_error_payload_is_not_exposed(monkeypatch):
    monkeypatch.setattr('backend.extraction.subprocess.run',
        lambda *args, **kwargs: SimpleNamespace(returncode=1, stdout=b'{"error":"PRIVATE-INPUT"}'))
    with pytest.raises(ValueError) as error:
        read_pdf(b'%PDF-FAKE')
    assert 'PRIVATE-INPUT' not in str(error.value)


def test_text_pdf_retains_page_but_does_not_establish_complete_coverage():
    result = asyncio.run(extract(SourceDocument(source_id='pdf'),
        pdf_bytes('Metformin | 500 mg | daily | tablet | oral'), 'label.pdf'))
    assert len(result['observations']) == 1
    assert result['source']['metadata']['source_coverage'] == 'incomplete'
    assert all(e['page'] == 1 for e in result['observations'][0]['evidence'])
    assert not result['observations'][0]['confirmed']


def test_scanned_or_blank_pdf_abstains():
    result = asyncio.run(extract(SourceDocument(source_id='scan'), pdf_bytes(), 'scan.pdf'))
    assert result['observations'] == []
    assert result['quality']['status'] == 'NEEDS_REVIEW'
    assert result['source']['metadata']['source_coverage'] == 'incomplete'


@pytest.mark.parametrize('kwargs', [{'pages':11}, {'password':'not-real-sensitive-data'}])
def test_out_of_scope_pdfs_are_rejected(kwargs):
    with pytest.raises(ValueError):
        read_pdf(pdf_bytes(**kwargs))


def test_validation_error_omits_uploaded_values():
    marker = 'PRIVATE-RAW-INPUT-DO-NOT-REFLECT'
    response = TestClient(api.app).post('/api/reconcile', json={'sources':marker,'observations':[]})
    assert response.status_code == 422
    assert marker not in response.text
    assert all('input' not in entry and 'ctx' not in entry for entry in response.json()['detail'])


def test_invalid_json_error_omits_uploaded_values():
    marker = 'PRIVATE-RAW-INVALID-JSON'
    response = TestClient(api.app).post('/api/reconcile', content='{"sources":' + marker,
                                      headers={'content-type':'application/json'})
    assert response.status_code == 422
    assert marker not in response.text


@pytest.mark.parametrize('origin', ['https://attacker.example', 'null', 'https://testserver', 'http://['])
def test_cross_origin_post_is_rejected_including_scheme_difference(origin):
    response = TestClient(api.app).post('/api/extract', data={'text':'Metformin | 500 mg'},
                                      headers={'Origin':origin})
    assert response.status_code == 403


def test_same_origin_request_and_security_headers():
    response = TestClient(api.app).post('/api/extract', data={'text':'Metformin | 500 mg'},
                                      headers={'Origin':'http://testserver'})
    assert response.status_code == 200
    assert response.headers['cache-control'] == 'no-store'
    assert "frame-ancestors 'none'" in response.headers['content-security-policy']
    assert response.headers['x-content-type-options'] == 'nosniff'
    assert response.headers['permissions-policy'] == 'camera=(), microphone=(), geolocation=()'


def test_busy_ingestion_does_not_consume_another_capacity_slot():
    assert api._capacity.acquire(blocking=False)
    assert api._capacity.acquire(blocking=False)
    try:
        response = TestClient(api.app).post('/api/extract', data={'text':'Metformin | 500 mg'})
        assert response.status_code == 429
        assert response.headers['retry-after'] == '5'
    finally:
        api._capacity.release()
        api._capacity.release()
    assert TestClient(api.app).post('/api/extract', data={'text':'Metformin | 500 mg'}).status_code == 200


def test_request_quota_does_not_block_health(monkeypatch):
    monkeypatch.setattr('backend.main.time.monotonic', lambda: 123)
    with api._rate_lock:
        api._rate['testclient'] = (123, 120)
    client = TestClient(api.app)
    assert client.post('/api/extract', data={'text':'Metformin | 500 mg'}).status_code == 429
    assert client.get('/api/health').status_code == 200


def test_request_body_limit_applies_before_parsing():
    response = TestClient(api.app).post('/api/reconcile', content=b'x'*(MAX_BYTES+65537),
                                      headers={'content-type':'application/json'})
    assert response.status_code == 413


def test_api_docs_work_with_local_assets_under_strict_csp():
    client=TestClient(api.app)
    page=client.get('/docs')
    assert page.status_code==200
    assert 'src="/api-reference.js"' in page.text
    assert 'cdn.jsdelivr.net' not in page.text
    assert client.get('/api-reference.js').status_code==200
    assert client.get('/openapi.json').json()['info']['version']=='0.2.0'
