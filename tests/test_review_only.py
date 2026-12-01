import asyncio
from backend.models import SourceDocument, MedicationObservation, Evidence, ReconcileRequest
from backend.provenance import seal_source
from backend.reconciliation import reconcile


def test_no_observations_never_looks_like_successful_agreement():
    report=asyncio.run(reconcile(ReconcileRequest(sources=[SourceDocument(source_id='a'),SourceDocument(source_id='b')],observations=[])))
    assert len(report['discrepancies'])==2
    assert all(item['type']=='UNCERTAIN' and item['requires_review'] for item in report['discrepancies'])


def test_model_association_remains_uncertain_even_with_signed_independent_ocr():
    line='Metformin 500 mg daily tablet oral'
    fields={'drug_name_raw':'Metformin','strength_raw':'500 mg','frequency_raw':'daily','dose_form_raw':'tablet','route_raw':'oral'}
    sources=[];observations=[]
    for source_id in ['a','b']:
        evidence=[Evidence(source_id=source_id,field=field,original_text=line,kind='ocr',image_reference=source_id,bounding_box=[0,0,1,1]) for field in fields]
        row=MedicationObservation(source_id=source_id,confirmed=True,evidence=evidence,**fields)
        source=SourceDocument(source_id=source_id,metadata={'extraction_kind':'model_inference','ocr_lines':[{'text':line,'bounding_box':[0,0,1,1]}],'extraction_observations':[row.model_dump()]})
        seal_source(source);sources.append(source);observations.append(row)
    result=asyncio.run(reconcile(ReconcileRequest(sources=sources,observations=observations)))
    assert {item['type'] for item in result['discrepancies']}=={'UNCERTAIN'}
