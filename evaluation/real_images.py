"""Measure permitted public photographs without treating abstention as OCR accuracy."""
import asyncio
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from fastapi.testclient import TestClient
from backend.extractors import LocalOCRMedicationExtractor
from backend.main import app
from backend.models import SourceDocument
from backend.ocr import tesseract_binary

ROOT=Path(__file__).resolve().parents[1]
FIELDS=('drug_name_raw','strength_raw')

def canonical(text):
    return re.sub(r'\s+','',(text or '').casefold())

def hits(fields, observed):
    return {field:any(canonical(row.get(field))==canonical(value) for row in observed)
            for field,value in fields.items() if field in FIELDS}

async def run():
    engine=tesseract_binary()
    if not engine:raise SystemExit('Install Tesseract English data for the external-image measurement.')
    manifest_path=ROOT/'datasets/real-images/manifest.json'
    manifest=json.loads(manifest_path.read_text())
    provider=LocalOCRMedicationExtractor()
    client=TestClient(app)
    cases=[]
    for case in manifest['cases']:
        path=manifest_path.parent/case['image_path'];data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=case['sha256']:raise ValueError('External corpus hash mismatch.')
        result=await provider.extract(SourceDocument(source_id=case['case_id']),data,'JPEG')
        fields=case['visible_fields']
        transcript=canonical(result.metadata.get('ocr_text',''))
        transcript_hits={field:canonical(value) in transcript for field,value in fields.items() if field in FIELDS}
        predicted=[row.model_dump() for row in result.observations]
        response=client.post('/api/extract',data={'source_id':case['case_id']+'-api','extractor_provider':'local_ocr'},files={'file':(path.name,data,'image/jpeg')})
        payload=response.json(); api_rows=payload.get('observations',[])
        cases.append({'case_id':case['case_id'],'sha256':case['sha256'],'scope':case['scope'],
                      'visible_fields':fields,'transcript_field_hits':transcript_hits,
                      'structured_field_hits':hits(fields,predicted),
                      'api_field_hits':hits(fields,api_rows),'provider_record_count':len(predicted),
                      'predicted_fields':[{field:row.get(field) for field in FIELDS} for row in predicted],
                      'ocr_transcript':result.metadata.get('ocr_text',''),
                      'api_status':response.status_code,'api_quality':payload.get('quality'),
                      'api_record_count':len(api_rows),
                      'expected_no_medication_records':case['expected_no_medication_records'],
                      'negative_control_passed':not predicted and not api_rows if case['expected_no_medication_records'] else None,
                      'all_provider_sources_incomplete':result.metadata.get('source_coverage')=='incomplete'})
    summary={'images':len(cases),'name_strength_targets':sum(len(case['transcript_field_hits']) for case in cases),
             'transcript_targets_found':sum(sum(case['transcript_field_hits'].values()) for case in cases),
             'structured_targets_found':sum(sum(case['structured_field_hits'].values()) for case in cases),
             'api_targets_found':sum(sum(case['api_field_hits'].values()) for case in cases),
             'api_requests_succeeded':sum(case['api_status']==200 for case in cases),
             'negative_controls':sum(case['expected_no_medication_records'] for case in cases),
             'negative_controls_passed':sum(case['negative_control_passed'] is True for case in cases)}
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'provider':'local_ocr',
            'engine':subprocess.run([engine,'--version'],capture_output=True,text=True,timeout=5).stdout.splitlines()[0],
            'manifest_sha256':hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            'method':'Three licensed public photographs, manually inspected before running. Two images have partial name/strength targets; one is a loose-pill negative control. Literal casefolded/whitespace-free transcript containment and structured equality are measured separately. Includes one non-English foil stress image. Provider measurement bypasses quality gate; API measurement includes it. No dataset-driven tuning. Not held out, clinical, or representative.',
            'summary':summary,'cases':cases}
    output=ROOT/'evaluation/results/real-images-smoke.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    return report

if __name__=='__main__':asyncio.run(run())
