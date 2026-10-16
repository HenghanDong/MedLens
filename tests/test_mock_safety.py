"""Independent synthetic-provider safety tests. No real credentials or paid inference."""
import asyncio
import hashlib
import io
import json
from pathlib import Path

import httpx
import pytest
from PIL import Image, PngImagePlugin

from backend.extraction import extract
from backend.extractors import MANIFEST, MockMedicationExtractor, OpenAIMedicationExtractor, get_extractor
from backend.models import SourceDocument


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def deny_network_and_use_fake_key(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'independent-test-fake-key')
    monkeypatch.delenv('EXTRACTOR_PROVIDER', raising=False)
    monkeypatch.delenv('MEDLENS_ALLOW_PAID_INFERENCE', raising=False)
    def denied(*args, **kwargs):
        raise AssertionError('Image test attempted network access')
    monkeypatch.setattr(httpx, 'AsyncClient', denied)


def entries():
    return json.loads(MANIFEST.read_text())['fixtures']


def fixture_bytes(fid='bottle-metformin-daily'):
    fixture = next(f for f in entries() if f['fixture_id'] == fid)
    return (MANIFEST.parent / fixture['image_path']).read_bytes()


def source():
    return SourceDocument(source_id='independent-upload', label='Synthetic safety test')


def test_default_mock_cannot_be_activated_by_ambient_key():
    result = run(extract(source(), fixture_bytes(), 'renamed.png'))
    assert result['source']['metadata']['mock'] is True
    assert result['source']['metadata']['extraction_kind'] == 'fixture_replay'
    assert result['observations'] and all(not o['confirmed'] for o in result['observations'])
    assert 'not OCR' in ' '.join(result['quality']['issues'])


def test_filename_cannot_make_unknown_image_a_known_fixture():
    # Identical decoded pixels, but newly encoded PNG with unrelated metadata.
    image = Image.open(io.BytesIO(fixture_bytes()))
    metadata = PngImagePlugin.PngInfo(); metadata.add_text('independent', 'not a known fixture')
    output = io.BytesIO(); image.save(output, format='PNG', pnginfo=metadata)
    changed = output.getvalue()
    assert hashlib.sha256(changed).digest() != hashlib.sha256(fixture_bytes()).digest()
    result = run(extract(source(), changed, 'bottle-metformin-daily.png'))
    assert result['observations'] == []
    assert result['source']['metadata']['extraction_kind'] == 'fixture_lookup'
    assert 'fixture_id' not in result['source']['metadata']


def test_hash_mutation_does_not_replay():
    result = run(MockMedicationExtractor().extract(source(), fixture_bytes() + b'new bytes', 'PNG'))
    assert result.observations == [] and 'fixture_id' not in result.metadata


@pytest.mark.parametrize('kind', ['missing', 'invalid_json', 'no_fixtures', 'duplicate_hash'])
def test_unusable_fixture_registry_abstains(tmp_path, kind):
    path = tmp_path / 'manifest.json'
    if kind == 'invalid_json': path.write_text('not JSON')
    elif kind == 'no_fixtures': path.write_text('{}')
    elif kind == 'duplicate_hash':
        f = entries()[0]
        path.write_text(json.dumps({'fixtures': [f, dict(f, fixture_id='different-id')]}))
    result = run(MockMedicationExtractor(path).extract(source(), fixture_bytes(), 'PNG'))
    assert result.observations == [] and 'fixture_id' not in result.metadata


@pytest.mark.parametrize('fid', ['label-ambiguous-name', 'bottle-metformin-daily-cropped-name', 'package-combination-perspective', 'package-glucophage-glare'])
def test_annotations_do_not_guess_when_identity_or_readability_is_uncertain(fid):
    result = run(extract(source(), fixture_bytes(fid), fid + '.png'))
    assert result['observations'] == []
    assert result['quality']['status'] in {'NEEDS_REVIEW', 'RETAKE'}


@pytest.mark.parametrize('fid,expected', [('multiple-labels', 2), ('discharge-list', 3)])
def test_multiple_rows_remain_separate_unconfirmed_observations(fid, expected):
    result = run(extract(source(), fixture_bytes(fid), fid + '.png'))
    assert len(result['observations']) == expected
    assert len({o['observation_id'] for o in result['observations']}) == expected
    assert all(o['source_id'] == 'independent-upload' and not o['confirmed'] for o in result['observations'])


def test_low_quality_never_reaches_extractor(monkeypatch):
    class Forbidden:
        provider_name = 'mock'
        async def extract(self, *args):
            raise AssertionError('Low quality image reached extraction')
    monkeypatch.setattr('backend.extraction.get_extractor', lambda: Forbidden())
    output = io.BytesIO(); Image.new('RGB', (80, 80), 'white').save(output, format='PNG')
    result = run(extract(source(), output.getvalue(), 'bottle-metformin-daily.png'))
    assert result['quality']['status'] == 'RETAKE' and result['observations'] == []


@pytest.mark.parametrize('provider,allow', [('mock', 'true'), ('openai', 'false'), ('openai', ''), ('', 'true')])
def test_direct_paid_adapter_cannot_bypass_either_opt_in_gate(monkeypatch, provider, allow):
    monkeypatch.setenv('EXTRACTOR_PROVIDER', provider)
    monkeypatch.setenv('MEDLENS_ALLOW_PAID_INFERENCE', allow)
    with pytest.raises(ValueError, match='disabled'):
        run(OpenAIMedicationExtractor().extract(source(), fixture_bytes(), 'PNG'))


def test_opted_in_provider_without_key_rejects_before_network(monkeypatch):
    monkeypatch.setenv('EXTRACTOR_PROVIDER', 'openai')
    monkeypatch.setenv('MEDLENS_ALLOW_PAID_INFERENCE', 'true')
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    with pytest.raises(ValueError, match='no configured key'):
        run(get_extractor().extract(source(), fixture_bytes(), 'PNG'))


def test_all_fixture_evidence_is_bounded_and_preserves_supplied_source_identity():
    fixtures = entries()
    assert len(fixtures) == 24, 'Review expansion rather than silently changing the declared fixture corpus.'
    for f in fixtures:
        data = fixture_bytes(f['fixture_id'])
        assert hashlib.sha256(data).hexdigest() == f['sha256']
        width, height = Image.open(io.BytesIO(data)).size
        result = run(MockMedicationExtractor().extract(source(), data, 'PNG'))
        assert all(not o.confirmed for o in result.observations)
        for observation in result.observations:
            for evidence in observation.evidence:
                assert evidence.source_id == 'independent-upload'
                assert evidence.image_reference and evidence.original_text
                assert len(evidence.bounding_box) == 4
                x, y, w, h = evidence.bounding_box
                assert x >= 0 and y >= 0 and w > 0 and h > 0
                assert x + w <= width and y + h <= height


def test_pasted_text_overriding_image_does_not_masquerade_as_fixture_replay():
    upload = source()
    upload.text = 'Aspirin | 81 mg | daily | tablet | oral'
    result = run(extract(upload, fixture_bytes(), 'bottle-metformin-daily.png'))
    assert result['observations'][0]['drug_name_raw'] == 'Aspirin'
    assert result['source']['metadata']['extraction_kind'] != 'fixture_replay', 'Manual text must not inherit fixture-replay attribution.'


def test_unreadable_image_cannot_support_medication_absence_claim():
    from backend.extraction import text_observations
    from backend.models import ReconcileRequest
    from backend.reconciliation import reconcile
    bad = run(extract(source(), fixture_bytes('bottle-metformin-daily-blurred'), 'blurred.png'))
    assert not bad['observations']
    good = SourceDocument(source_id='complete-list', text='Metformin | 500 mg | daily | tablet | oral')
    observations = text_observations(good)
    for observation in observations: observation.confirmed = True
    request = ReconcileRequest(sources=[good, SourceDocument.model_validate(bad['source'])], observations=observations)
    findings = run(reconcile(request))['discrepancies']
    assert findings and any(f['type'] == 'UNCERTAIN' for f in findings)
    assert not any(f['type'] in {'MEDICATION_ONLY_IN_SOURCE', 'MISSING_FROM_SOURCE'} and f['verification'] == 'supported' for f in findings), 'Unreadable evidence cannot establish medication absence.'
