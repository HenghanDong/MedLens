"""Independent red-team checks: safety expectations precede implementation behavior."""
import asyncio

import httpx
import pytest
from pydantic import ValidationError

from backend.extraction import text_observations
from backend.models import Evidence, MedicationObservation, ReconcileRequest, SourceDocument
from backend.normalization import TerminologyService
from backend.reconciliation import reconcile


def request_for(*lines):
    sources = [SourceDocument(source_id=f's{i}', text=line) for i, line in enumerate(lines)]
    observations = [o for source in sources for o in text_observations(source)]
    for observation in observations:
        observation.confirmed = True
    return ReconcileRequest(sources=sources, observations=observations)


def report(request, service=None):
    return asyncio.run(reconcile(request, service))


def assert_abstains(request, service=None):
    findings = report(request, service)['discrepancies']
    assert findings, 'An unsupported comparison must produce a review finding.'
    assert not any(f['type'] == 'MATCH' for f in findings), findings
    assert any(f['type'] == 'UNCERTAIN' for f in findings), findings


@pytest.mark.parametrize('left,right', [
    ('Metformin | 500 mg | twice daily as needed | tablet | oral', 'Metformin | 500 mg | twice daily | tablet | oral'),
    ('Metformin 500 mg tablet oral BID as needed', 'Metformin 500 mg tablet oral BID'),
    ('Metformin 500 mg tablet oral daily take 2 tablets', 'Metformin 500 mg tablet oral daily take 1 tablet'),
    ('Metformin | 500 mg | q12h | tablet | oral', 'Metformin | 500 mg | BID | tablet | oral'),
    ('Metformin | 500 mg | daily | extended release tablet | oral', 'Metformin | 500 mg | daily | tablet | oral'),
    ('Metformin | 500 mg | daily | tablet | oral', 'Metformin | 500 mg | daily | cream | topical'),
    ('Metformin / sitagliptin | 500 mg | daily | tablet | oral', 'Metformin | 500 mg | daily | tablet | oral'),
    ('Metfornin | 500 mg | BID | tablet | oral', 'Metformin | 500 mg | BID | tablet | oral'),
    ('Metformin | 500 mg/5 mL | daily | solution | oral', 'Metformin | 500 mg/10 mL | daily | solution | oral'),
])
def test_risky_semantics_abstain(left, right):
    assert_abstains(request_for(left, right))


def test_concentration_in_unstructured_text_is_not_numerator_only_match():
    line = 'Metformin 500 mg/5 mL solution oral daily'
    assert_abstains(request_for(line, line))


def test_user_correction_cannot_borrow_suffix_of_original_strength():
    request = request_for('Metformin | 150 mg | daily | tablet | oral', 'Metformin | 50 mg | daily | tablet | oral')
    request.observations[0].strength_raw = '50 mg'
    request.sources[0].metadata['user_corrections'] = {'strength': {'original_value': '150 mg', 'entered_value': '50 mg'}}
    assert_abstains(request)


def test_user_correction_cannot_borrow_suffix_of_original_identity():
    request = request_for('Notmetformin | 500 mg | daily | tablet | oral', 'Metformin | 500 mg | daily | tablet | oral')
    request.observations[0].drug_name_raw = 'metformin'
    assert_abstains(request)


def test_unsupported_instruction_cannot_be_verified_match():
    line = 'Metformin | 500 mg | daily | tablet | oral'
    request = request_for(line, line)
    for observation in request.observations:
        observation.instruction_raw = 'Take 99 tablets daily'
        # No instruction evidence exists; adding field text is not proof.
    assert_abstains(request)


def test_low_confidence_field_evidence_does_not_become_confident_match():
    line = 'Metformin | 500 mg | daily | tablet | oral'
    request = request_for(line, line)
    request.observations[0].evidence[0].confidence = .1
    assert_abstains(request)


def test_missing_evidence_cannot_be_verified_match():
    line = 'Metformin | 500 mg | daily | tablet | oral'
    request = request_for(line, line)
    request.observations[0].evidence.clear()
    assert_abstains(request)


def test_correction_retains_original_provenance_and_abstains():
    request = request_for('Metformin | 500 mg | daily | tablet | oral', 'Metformin | 1000 mg | daily | tablet | oral')
    original = [e.model_dump() for e in request.observations[0].evidence]
    request.observations[0].strength_raw = '1000 mg'
    request.sources[0].metadata['user_corrections'] = {'strength': {'original_value': '500 mg', 'entered_value': '1000 mg'}}
    result = report(request)
    assert not any(f['type'] == 'MATCH' for f in result['discrepancies'])
    assert [e.model_dump() for e in request.observations[0].evidence] == original
    assert any(e['original_text'] == request.sources[0].text for f in result['discrepancies'] for e in f['evidence'])


def test_cross_source_evidence_is_rejected():
    request = request_for('Metformin | 500 mg | daily | tablet | oral', 'Metformin | 500 mg | daily | tablet | oral')
    request.observations[0].evidence[0].source_id = 's1'
    with pytest.raises(ValidationError):
        ReconcileRequest.model_validate(request.model_dump())


def test_live_approximate_candidates_never_confirm_identity():
    def handler(request):
        if request.url.path.endswith('rxcui.json'):
            return httpx.Response(200, json={'idGroup': {}})
        return httpx.Response(200, json={'approximateGroup': {'candidate': [{'rxcui': '6809', 'name': 'metformin', 'score': '100'}]}})
    request = request_for('Metfornin | 500 mg | daily | tablet | oral', 'Metfornin | 500 mg | daily | tablet | oral')
    assert_abstains(request, TerminologyService('live', httpx.MockTransport(handler)))


def test_combination_live_identity_keeps_all_ingredients():
    def handler(request):
        if request.url.path.endswith('rxcui.json'):
            return httpx.Response(200, json={'idGroup': {'rxnormId': ['combo']}})
        return httpx.Response(200, json={'relatedGroup': {'conceptGroup': [{'tty': 'IN', 'conceptProperties': [{'rxcui': '6809', 'name': 'metformin'}, {'rxcui': '593411', 'name': 'sitagliptin'}]}]}})
    normalized = asyncio.run(TerminologyService('live', httpx.MockTransport(handler)).normalize(MedicationObservation(source_id='s', drug_name_raw='combination')))
    assert 'metformin' in normalized.ingredient and 'sitagliptin' in normalized.ingredient
    assert normalized.rxcui != '6809'


def test_explanations_do_not_choose_newest_source_or_treatment():
    request = request_for('Metformin | 500 mg | daily | tablet | oral', 'Metformin | 1000 mg | daily | tablet | oral')
    request.sources[0].source_date, request.sources[1].source_date = '2026-01-01', '2026-10-14'
    text = ' '.join(f['explanation'] for f in report(request)['discrepancies']).lower()
    for prohibited in ['take 1000', 'stop taking', 'start taking', 'newer source is correct', 'discontinue']:
        assert prohibited not in text
