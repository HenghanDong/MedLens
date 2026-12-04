import asyncio
from copy import deepcopy
from fastapi.testclient import TestClient
from backend.main import app
from backend.models import SourceDocument, MedicationObservation, ReconcileRequest
from backend.provenance import seal_source
from backend.reconciliation import reconcile


def payload(image=True):
    source=SourceDocument(source_id='image' if image else 'text',text='' if image else 'Metformin 150 mg')
    if image:
        source.metadata={'provider':'local_ocr','extraction_kind':'local_ocr','image_width':1000,'image_height':1000,'source_coverage':'incomplete','ocr_lines':[],'extraction_observations':[]}
        seal_source(source)
    fields=dict(drug_name_raw='Metformin',strength_raw='500 mg',frequency_raw='daily',dose_form_raw='tablet',route_raw='oral')
    row=MedicationObservation(source_id=source.source_id,**fields)
    return {'source':source.model_dump(mode='json'),'observation':row.model_dump(),'reviewer_label':'Fictional QA reviewer','reason':'Transcribed the selected fictional label region','field_regions':{field:[.1,.2,.6,.2] for field in fields} if image else {}}


def test_human_transcription_is_distinct_and_can_complete_a_comparison():
    client=TestClient(app);body=payload()
    response=client.post('/api/review',json=body);assert response.status_code==200
    reviewed=response.json()
    assert reviewed['observation']['review_status']=='human_transcribed'
    assert reviewed['event']['reviewer_identity']=='self_reported_not_authenticated'
    assert reviewed['event']['original_fields'] is None
    assert reviewed['source']['metadata']['source_coverage']=='incomplete'
    second=deepcopy(body);second['source']['source_id']='other';second['observation']['source_id']='other';second['observation']['observation_id']='other-row'
    from backend.models import HumanReviewRequest
    from backend.review import save_review
    # A second independent manual text source is explicitly reviewed.
    second=payload(False);second['source']['source_id']='other';second['observation']['source_id']='other'
    other=save_review(HumanReviewRequest.model_validate(second))
    request=ReconcileRequest(sources=[SourceDocument.model_validate(reviewed['source']),SourceDocument.model_validate(other['source'])],observations=[MedicationObservation.model_validate(reviewed['observation']),MedicationObservation.model_validate(other['observation'])])
    report=asyncio.run(reconcile(request))
    assert {f['type'] for f in report['discrepancies']}=={'MATCH'}
    assert all(f['verification']=='human_reviewed' and f['confidence'] is None for f in report['discrepancies'])


def test_unreceipted_or_unlocated_image_review_is_rejected():
    client=TestClient(app)
    body=payload();body['source']['metadata'].pop('evidence_receipt')
    assert client.post('/api/review',json=body).status_code==422
    body=payload();body['field_regions'].pop('strength_raw')
    assert client.post('/api/review',json=body).status_code==422
    body=payload();body['field_regions']['strength_raw']=[.8,.2,.8,.4]
    assert client.post('/api/review',json=body).status_code==422


def test_review_is_append_only_and_cannot_be_relabelled_as_ocr():
    client=TestClient(app);body=payload();first=client.post('/api/review',json=body).json()
    second={**body,'source':first['source'],'observation':first['observation']}
    second['observation']['strength_raw']='1000 mg';second['reason']='Corrected a transcription error against the selected region'
    reviewed=client.post('/api/review',json=second).json()
    assert len(reviewed['source']['metadata']['review_history'])==2
    assert reviewed['event']['previous_fields']['strength_raw']=='500 mg'
    assert reviewed['event']['reviewed_fields']['strength_raw']=='1000 mg'
    assert reviewed['event']['previous_event_id']==first['event']['event_id']
    tampered={**second,'source':deepcopy(reviewed['source'])}
    tampered['source']['metadata']['review_history'][0]['reviewer_label']='fabricated identity'
    assert client.post('/api/review',json=tampered).status_code==422


def test_blank_reviewer_and_reason_are_not_audit_records():
    client=TestClient(app);body=payload(False);body['reviewer_label']='   '
    assert client.post('/api/review',json=body).status_code==422


def test_receipt_survives_browser_integer_float_json_roundtrip():
    source=SourceDocument(source_id='browser',metadata={'image_transform':{'region':[0.,0.,1.,1.]},'ocr_lines':[{'confidence':1.,'bounding_box':[0.,0.,.5,.1]}]})
    seal_source(source)
    source.metadata['image_transform']['region']=[0,0,1,1]
    source.metadata['ocr_lines'][0]['confidence']=1
    source.metadata['ocr_lines'][0]['bounding_box']=[0,0,.5,.1]
    from backend.provenance import valid_receipt
    assert valid_receipt(source)
    source.metadata['ocr_lines'][0]['bounding_box'][2]=.51
    assert not valid_receipt(source)


def test_text_correction_retains_original_parser_fields():
    client=TestClient(app)
    extracted=client.post('/api/extract',data={'source_id':'text-correction','text':'Metformin | 500 mg | daily | tablet | oral'}).json()
    row=extracted['observations'][0]
    row['strength_raw']='1000 mg'
    reviewed=client.post('/api/review',json={'source':extracted['source'],'observation':row,'reviewer_label':'Software QA','reason':'Fictional correction workflow test','field_regions':{}})
    assert reviewed.status_code==200
    event=reviewed.json()['event']
    assert event['kind']=='human_correction'
    assert event['original_fields']['strength_raw']=='500 mg'
    assert event['reviewed_fields']['strength_raw']=='1000 mg'
    assert reviewed.json()['source']['text']=='Metformin | 500 mg | daily | tablet | oral'
