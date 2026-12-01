"""Development-corpus measurement of the real local OCR provider (not mock replay).

Runs the provider directly to benchmark perception separately from upstream image
quality gates. All source files are authored synthetic data. Not clinical validation,
not a held-out benchmark, and no paid inference or remote terminology calls.
"""
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from backend.extractors import LocalOCRMedicationExtractor
from backend.models import SourceDocument
from backend.ocr import tesseract_binary

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['drug_name_raw','strength_raw','frequency_raw','dose_form_raw','route_raw','instruction_raw']


def canonical(value):
    return ' '.join((value or '').casefold().split())


async def run():
    engine=tesseract_binary()
    if not engine:
        raise SystemExit('Install Tesseract English data before running this optional real OCR benchmark.')
    gold_path=ROOT/'datasets/vision/gold.json'
    gold=json.loads(gold_path.read_text())
    field_stats={field:{'expected':0,'correct':0,'wrong':0,'missing':0,'extra':0} for field in FIELDS}
    cases=[]
    provider=LocalOCRMedicationExtractor()
    exact_cases=0; legible_cases=0
    names=Counter()
    for case in gold['cases']:
        image_path=gold_path.parent/case['image_path']
        data=image_path.read_bytes()
        result=await provider.extract(SourceDocument(source_id=case['fixture_id']),data,'PNG')
        predicted=[row.model_dump() for row in result.observations]
        target=case['future_vision_gold']
        expected=target['observations']
        exact=None
        if target['readability']=='legible':
            legible_cases+=1
            # Authored records are ordered top-to-bottom in the rendered source.
            # Match by row order, including OCR name failures, without cherry-picking.
            exact=len(predicted)==len(expected)
            for i in range(max(len(expected),len(predicted))):
                e=expected[i] if i<len(expected) else {}
                p=predicted[i] if i<len(predicted) else {}
                for field in FIELDS:
                    ev,pv=canonical(e.get(field)),canonical(p.get(field))
                    stat=field_stats[field]
                    if ev:
                        stat['expected']+=1
                        if pv==ev:stat['correct']+=1
                        elif not pv:stat['missing']+=1
                        else:stat['wrong']+=1
                    elif pv:stat['extra']+=1
                    if ev!=pv:exact=False
            exact_cases+=int(exact)
            expected_names=Counter(canonical(row['drug_name_raw']) for row in expected)
            predicted_names=Counter(canonical(row['drug_name_raw']) for row in predicted)
            names['correct']+=sum((expected_names & predicted_names).values())
            names['missing']+=sum((expected_names - predicted_names).values())
            names['extra']+=sum((predicted_names - expected_names).values())
        cases.append({'case_id':case['fixture_id'],'sha256':hashlib.sha256(data).hexdigest(),'gold_readability':target['readability'],'expected_records':len(expected) if target['readability']=='legible' else None,'predicted_records':len(predicted),'exact_record_fields':exact,'predicted_fields':[{field:row.get(field) for field in FIELDS} for row in predicted],'all_fields_have_spatial_evidence':all(e.bounding_box and e.kind=='ocr' for row in result.observations for e in row.evidence),'coverage':result.metadata['source_coverage']})
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'provider':'local_ocr','engine':subprocess.run([engine,'--version'],capture_output=True,text=True,timeout=5).stdout.splitlines()[0],'corpus':'24 project-authored synthetic development images; NOT held out or clinical','gold_sha256':hashlib.sha256(gold_path.read_bytes()).hexdigest(),'method':'Provider directly, quality gate not applied; literal fields casefolded/whitespace collapsed; top-to-bottom row alignment; partial/unreliable images excluded from exact-field denominators and retained as stress observations. Confidence is not calibrated.','images':len(cases),'legible_images':legible_cases,'partial_or_unreliable_images':len(cases)-legible_cases,'exact_legible_cases':exact_cases,'fields':field_stats,'medication_names':dict(names),'all_sources_incomplete':all(case['coverage']=='incomplete' for case in cases),'cases':cases}
    out=ROOT/'evaluation/results/local-ocr-development.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
    return report


if __name__=='__main__':
    asyncio.run(run())
