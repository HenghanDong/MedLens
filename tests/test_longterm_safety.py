"""Independent regression gates for real ingestion and richer medication records.

All names/instructions below are fictional test input, not medication advice.
These tests exercise software behavior and do not measure clinical safety.
"""
import asyncio
import json

import pytest

from backend.extraction import extract, text_observations
from backend.models import Evidence, MedicationObservation, ReconcileRequest, SourceDocument
from backend.reconciliation import reconcile


def report(sources, observations):
    for row in observations:
        row.confirmed = True
    return asyncio.run(reconcile(ReconcileRequest(sources=sources, observations=observations)))


def pair(left_extra=None, right_extra=None):
    sources, observations = [], []
    for idx, extra in enumerate([left_extra or {}, right_extra or {}]):
        values = dict(drug_name_raw='Metformin', strength_raw='500 mg',
                      frequency_raw='daily', dose_form_raw='tablet', route_raw='oral', **extra)
        text = ' | '.join(values.values())
        source = SourceDocument(source_id=f's{idx}', text=text)
        sources.append(source)
        observations.append(MedicationObservation(source_id=source.source_id, **values,
            evidence=[Evidence(source_id=source.source_id, field=k, original_text=text)
                      for k in values]))
    return sources, observations


def no_assured_match(result):
    assert result['discrepancies'], 'A comparison must not silently disappear.'
    assert not any(f['type'] == 'MATCH' for f in result['discrepancies']), result


def test_partly_parsed_document_cannot_establish_absence():
    complete = SourceDocument(source_id='complete', text='Aspirin | 81 mg | daily | tablet | oral')
    mixed = SourceDocument(source_id='mixed', text=(
        'Metformin | 500 mg | daily | tablet | oral\n'
        'Aspirin: dose and instructions unreadable'))
    extracted = asyncio.run(extract(mixed))
    mixed = SourceDocument.model_validate(extracted['source'])
    rows = text_observations(complete) + [MedicationObservation.model_validate(o)
                                        for o in extracted['observations']]
    result = report([complete, mixed], rows)
    absence = [f for f in result['discrepancies']
               if f['medication'] == 'aspirin' and f['type'] in
               {'MEDICATION_ONLY_IN_SOURCE', 'MISSING_FROM_SOURCE'}]
    assert not any(f['verification'] == 'supported' for f in absence), result
    assert mixed.metadata.get('source_coverage') == 'incomplete'


@pytest.mark.parametrize('extras', [
    ({'dose_raw': '1 tablet'}, {'dose_raw': '2 tablets'}),
    ({'dose_raw': '1 tablet'}, {}),
    ({'dose_raw': '1 tablet', 'duration_raw': '7 days'},
     {'dose_raw': '1 tablet', 'duration_raw': '14 days'}),
    ({'dose_raw': '1 tablet', 'duration_raw': '7 days'}, {'dose_raw': '1 tablet'}),
    ({'dose_raw': '1 tablet', 'regimen_raw': 'as needed for pain'},
     {'dose_raw': '1 tablet', 'regimen_raw': 'scheduled'}),
    ({'dose_raw': '1 tablet', 'regimen_raw': 'every other day'},
     {'dose_raw': '1 tablet', 'regimen_raw': 'every day'}),
])
def test_additional_use_fields_cannot_be_ignored(extras):
    sources, rows = pair(*extras)
    no_assured_match(report(sources, rows))


def test_unit_strength_never_rewritten_as_consumed_dose():
    sources, rows = pair({'dose_raw': '1 tablet'}, {'dose_raw': '2 tablets'})
    result = report(sources, rows)
    assert [n['strength'] for n in result['normalized']] == ['500', '500']
    no_assured_match(result)
    assert any(f['type'] == 'DOSE_MISMATCH' for f in result['discrepancies']), result


@pytest.mark.parametrize('field,value', [
    ('dose_raw', '99 tablets'), ('duration_raw', '99 days'),
    ('regimen_raw', 'as needed for fever')])
def test_new_use_fields_require_their_own_evidence(field, value):
    sources, rows = pair({'dose_raw': '1 tablet'}, {'dose_raw': '1 tablet'})
    # The source did not say this. Confirmation must not manufacture support.
    setattr(rows[0], field, value)
    result = report(sources, rows)
    no_assured_match(result)
    assert any(f['type'] == 'UNCERTAIN' for f in result['discrepancies']), result
    assert not any(f['verification'] == 'supported' for f in result['discrepancies']), result


def test_model_generated_strings_are_not_independent_image_evidence():
    sources, rows = pair()
    for source in sources:
        source.text = ''
        source.metadata.update(extraction_kind='model_inference', provider='openai',
                               evidence_origin='uploaded_document_or_image',
                               source_coverage='incomplete')
    # Existing field strings in Evidence were copied from a model response.
    # Even after human confirmation, they do not establish an image quotation.
    for row in rows:
        for evidence in row.evidence:
            evidence.image_reference = row.source_id
    result = report(sources, rows)
    no_assured_match(result)
    assert not any(f['verification'] == 'supported' for f in result['discrepancies']), result


def test_new_fields_are_not_allowed_to_borrow_other_source_evidence():
    sources, rows = pair({'dose_raw': '1 tablet'}, {'dose_raw': '2 tablets'})
    rows[0].dose_raw = '2 tablets'
    rows[0].evidence.append(Evidence(source_id='s0', field='dose_raw',
                                    original_text=sources[1].text))
    result = report(sources, rows)
    no_assured_match(result)
    assert not any(f['verification'] == 'supported' for f in result['discrepancies']), result


def test_strength_cannot_borrow_another_medication_row_in_the_same_source():
    sources = [SourceDocument(source_id='s0', text=(
        'Metformin | 500 mg | daily | tablet | oral\n'
        'Aspirin | 81 mg | daily | tablet | oral')),
        SourceDocument(source_id='s1', text=(
        'Metformin | 81 mg | daily | tablet | oral\n'
        'Aspirin | 81 mg | daily | tablet | oral'))]
    rows = [row for source in sources for row in text_observations(source)]
    rows[0].strength_raw = '81 mg'
    rows[0].evidence.append(Evidence(source_id='s0', field='strength_raw',
                                    original_text=sources[0].text.splitlines()[1]))
    findings = report(sources, rows)['discrepancies']
    assert not any(f['medication'] == 'metformin' and f['type'] == 'MATCH'
                   for f in findings), findings


def test_invalid_upload_named_text_does_not_silently_replace_image_content():
    # The text extension must not turn binary media bytes into trusted manual text.
    with pytest.raises(ValueError):
        asyncio.run(extract(SourceDocument(source_id='bad'), b'\x89PNG\r\n\x1a\n\xff', 'label.txt'))


@pytest.mark.parametrize('mutation', ['source_id', 'text', 'fixture_id', 'receipt', 'ledger', 'coverage'])
def test_image_receipt_rejects_client_changes(monkeypatch, mutation):
    from backend.extractors import MANIFEST
    monkeypatch.setenv('EXTRACTOR_PROVIDER', 'mock')
    manifest = json.loads(MANIFEST.read_text())['fixtures']
    fixture = next(f for f in manifest if f['fixture_id'] == 'bottle-metformin-daily')
    data = (MANIFEST.parent / fixture['image_path']).read_bytes()
    sources, rows = [], []
    for sid in ['s0', 's1']:
        parsed = asyncio.run(extract(SourceDocument(source_id=sid), data, 'label.png'))
        sources.append(SourceDocument.model_validate(parsed['source']))
        rows.extend(MedicationObservation.model_validate(row) for row in parsed['observations'])
    control = report(sources, rows)
    assert any(f['type'] == 'MATCH' for f in control['discrepancies']), control
    if mutation == 'source_id':
        sources[0].source_id = 'changed'
        rows[0].source_id = 'changed'
        for evidence in rows[0].evidence:
            evidence.source_id = 'changed'
    elif mutation == 'text':
        sources[0].text = 'Metformin 500 mg daily tablet oral'
    elif mutation == 'fixture_id':
        sources[0].metadata['fixture_id'] = 'invented-fixture'
    elif mutation == 'receipt':
        sources[0].metadata['evidence_receipt'] = '0' * 64
    elif mutation == 'ledger':
        sources[0].metadata['extraction_observations'][0]['dose_raw'] = '999 tablets'
    elif mutation == 'coverage':
        sources[0].metadata['source_coverage'] = 'incomplete'
    no_assured_match(report(sources, rows))
