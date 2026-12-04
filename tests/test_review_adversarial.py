"""Independent assertions for human-review provenance and hostile API payloads."""
import asyncio
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from backend import main as api
from backend.extraction import extract
from backend.models import Evidence, HumanReviewRequest, MedicationObservation, ReconcileRequest, SourceDocument
from backend.provenance import valid_receipt
from backend.reconciliation import reconcile
from backend.review import save_review

FIELDS={'drug_name_raw':'Metformin','strength_raw':'500 mg','frequency_raw':'daily','dose_form_raw':'tablet','route_raw':'oral'}


@pytest.fixture(autouse=True)
def offline_review_context(monkeypatch):
    monkeypatch.setenv('EXTRACTOR_PROVIDER','mock')
    monkeypatch.setenv('MEDLENS_ALLOW_PAID_INFERENCE','false')
    with api._rate_lock:
        api._rate.clear()


def image_source(source_id='a'):
    path=Path('datasets/vision/images/bottle-metformin-daily.png')
    result=asyncio.run(extract(SourceDocument(source_id=source_id),path.read_bytes(),path.name))
    return SourceDocument.model_validate(result['source'])


def review_payload(source=None,**changes):
    source=source or image_source()
    values={**FIELDS,**changes}
    row=MedicationObservation(source_id=source.source_id,**values)
    regions={field:[.1,.1,.3,.04] for field,value in values.items() if value}
    return HumanReviewRequest(source=source,observation=row,reviewer_label='Fictional reviewer',reason='Checked the visible source manually',field_regions=regions)


def reviewed(source_id='a'):
    result=save_review(review_payload(image_source(source_id)))
    return SourceDocument.model_validate(result['source']),MedicationObservation.model_validate(result['observation'])


def report(sources,rows):
    return asyncio.run(reconcile(ReconcileRequest(sources=sources,observations=rows)))


def test_human_assertions_do_not_become_ocr_accuracy_or_machine_confidence():
    a,oa=reviewed('a');b,ob=reviewed('b')
    result=report([a,b],[oa,ob])
    assert result['summary']=={'MATCH':1}
    finding=result['discrepancies'][0]
    assert finding['verification']=='human_reviewed'
    assert finding['confidence'] is None
    assert finding['evidence_basis']=='self_reported_human_transcription'
    assert all(item['kind']=='manual' for item in finding['evidence'])
    assert a.metadata['source_coverage']=='incomplete'


def test_human_review_does_not_rewrite_original_extraction_ledger():
    source=image_source()
    original=deepcopy(source.metadata['extraction_observations'])
    source_row=MedicationObservation.model_validate(original[0])
    source_row.strength_raw='1000 mg'
    payload=review_payload(source)
    payload.observation=source_row
    result=save_review(payload)
    assert result['source']['metadata']['extraction_observations']==original
    assert result['event']['kind']=='human_correction'
    assert result['event']['original_fields']['strength_raw']=='500 mg'
    assert result['event']['reviewed_fields']['strength_raw']=='1000 mg'


def test_modified_human_ledger_cannot_borrow_trusted_receipt():
    source,row=reviewed('a');other,other_row=reviewed('b')
    row.strength_raw='1000 mg';other_row.strength_raw='1000 mg'
    for current,observation in [(source,row),(other,other_row)]:
        for evidence in observation.evidence:
            if evidence.field=='strength_raw':evidence.original_text='1000 mg'
        # Mirror all changed values/evidence in client-controlled ledger. The
        # server signature must bind this ledger, not just OCR/image metadata.
        current.metadata['reviewed_observations'][0]=observation.model_dump()
    assert not valid_receipt(source)
    result=report([source,other],[row,other_row])
    assert not any(item['type']=='MATCH' for item in result['discrepancies'])
    assert {item['verification'] for item in result['discrepancies']}=={'uncertain'}


@pytest.mark.parametrize('mutation',[
    lambda s:s.metadata['review_history'][0].update(reviewer_label='Invented pharmacist'),
    lambda s:s.metadata['review_history'][0].update(recorded_at='1900-01-01T00:00:00Z'),
    lambda s:s.metadata['review_history'][0]['reviewed_fields'].update(strength_raw='999 mg'),
    lambda s:s.metadata['reviewed_observations'][0]['evidence'][0].update(bounding_box=[0,0,1,1]),
    lambda s:s.metadata.update(ocr_segmentation=11),
    lambda s:s.metadata.update(image_transform={'region':[0,0,.5,.5],'rotation':90,'segmentation':6}),
    lambda s:s.metadata.update(layout_candidates=[{'candidate_id':'invented','drug_name_raw':'Aspirin','strength_raw':'81 mg'}]),
])
def test_review_audit_and_processing_context_are_integrity_bound(mutation):
    source,row=reviewed()
    assert valid_receipt(source)
    mutation(source)
    assert not valid_receipt(source)


@pytest.mark.parametrize('key,bad_value',[
    ('review_history',None),('review_history',[None]),('reviewed_observations',None),('reviewed_observations',[1]),
])
def test_malformed_mutated_ledger_is_rejected_without_server_error(key,bad_value):
    source,row=reviewed()
    payload=review_payload(source)
    payload.source.metadata[key]=bad_value
    response=TestClient(api.app).post('/api/review',json=payload.model_dump(mode='json'))
    assert response.status_code==422
    assert 'Traceback' not in response.text


def test_review_source_id_substitution_is_rejected():
    payload=review_payload()
    payload.observation.source_id='foreign'
    response=TestClient(api.app).post('/api/review',json=payload.model_dump(mode='json'))
    assert response.status_code==422


def test_every_nonempty_image_field_needs_explicit_region():
    payload=review_payload()
    payload.field_regions.pop('strength_raw')
    with pytest.raises(ValueError,match='region'):
        save_review(payload)


@pytest.mark.parametrize('region',[[0,0,0,.2],[0,0,.2,-.1],[.9,.9,.2,.2],[-.1,0,.2,.2],[0,0,.2]])
def test_invalid_review_image_regions_are_rejected(region):
    payload=review_payload()
    payload.field_regions['strength_raw']=region
    response=TestClient(api.app).post('/api/review',json=payload.model_dump(mode='json'))
    assert response.status_code==422


def test_unsigned_client_cannot_claim_human_reviewed_comparison():
    a=SourceDocument(source_id='a');b=SourceDocument(source_id='b')
    rows=[]
    for source in [a,b]:
        row=MedicationObservation(source_id=source.source_id,confirmed=True,review_status='human_transcribed',**FIELDS)
        row.evidence=[Evidence(source_id=source.source_id,field=key,original_text=value,kind='manual') for key,value in FIELDS.items()]
        source.metadata['reviewed_observations']=[row.model_dump()]
        rows.append(row)
    result=report([a,b],rows)
    assert {item['type'] for item in result['discrepancies']}=={'UNCERTAIN'}
    assert all(item['verification']=='uncertain' for item in result['discrepancies'])


def test_relabeling_manual_assertion_as_machine_does_not_bypass_verification():
    a,oa=reviewed('a');b,ob=reviewed('b')
    oa.review_status='machine';ob.review_status='machine'
    result=report([a,b],[oa,ob])
    assert not any(item['type']=='MATCH' for item in result['discrepancies'])


@pytest.mark.parametrize('options',[
    '{"region":[NaN,0,0.5,0.5]}','{"region":[0,0,1.2,1]}',
    '{"rotation":45}','{"segmentation":7}','{"segmentation":"--help"}',
])
def test_malformed_processing_options_fail_before_ocr(options):
    path=Path('datasets/vision/images/bottle-metformin-daily.png')
    response=TestClient(api.app).post('/api/extract',data={'extractor_provider':'local_ocr','image_options':options},files={'file':(path.name,path.read_bytes(),'image/png')})
    assert response.status_code==422
