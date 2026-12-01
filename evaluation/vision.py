"""Offline image-upload contract evaluation. This is NOT an OCR accuracy study."""
import asyncio,hashlib,io,json,os
from pathlib import Path
from unittest.mock import patch
from PIL import Image,PngImagePlugin
from backend.extraction import extract
from backend.models import SourceDocument,ReconcileRequest,MedicationObservation
from backend.reconciliation import reconcile
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'datasets/vision'
FIELDS=['drug_name_raw','strength_raw','frequency_raw','dose_form_raw','route_raw','instruction_raw']
PAIRS=[
 ('frequency','bottle-metformin-daily','discharge-list',['FREQUENCY_MISMATCH','MEDICATION_ONLY_IN_SOURCE','MISSING_FROM_SOURCE']),
 ('match','bottle-atorvastatin','discharge-list',['MATCH','MEDICATION_ONLY_IN_SOURCE','MISSING_FROM_SOURCE']),
 ('brand','package-glucophage','discharge-list',['MATCH','MEDICATION_ONLY_IN_SOURCE','MISSING_FROM_SOURCE']),
 ('strength','bottle-strength-conflict','discharge-list',['STRENGTH_MISMATCH','MEDICATION_ONLY_IN_SOURCE','MISSING_FROM_SOURCE']),
 ('interval','package-interval','discharge-list',['UNCERTAIN','MEDICATION_ONLY_IN_SOURCE','MISSING_FROM_SOURCE']),
 ('duplicates','multiple-labels','bottle-metformin-daily',['POSSIBLE_DUPLICATE','UNCERTAIN']),
 ('spelling','label-spelling-noise','bottle-metformin-daily',['UNCERTAIN']),
 ('unreadable','bottle-metformin-daily-blurred','discharge-list',['UNCERTAIN']),
 ('release-form','package-release-form','bottle-metformin-daily',['UNCERTAIN']),
 ('concentration','bottle-concentration','bottle-metformin-daily',['UNCERTAIN']),
 ('prn','label-prn','label-prn',['UNCERTAIN']),
 ('missing-fields','discharge-missing-fields','discharge-list',['UNCERTAIN','MEDICATION_ONLY_IN_SOURCE','MISSING_FROM_SOURCE']),
]
async def evaluate():
    os.environ['EXTRACTOR_PROVIDER']='mock';os.environ['MEDLENS_ALLOW_PAID_INFERENCE']='false'
    manifest=json.loads((DATA/'manifest.json').read_text());gold=json.loads((DATA/'gold.json').read_text());results=[];extracted={}
    lookup={g['fixture_id']:g for g in gold['cases']}
    # No network is allowed at this boundary. A configured key cannot change this run.
    with patch('httpx.AsyncClient',side_effect=AssertionError('Offline evaluation attempted a network request')):
      for f in manifest['fixtures']:
        data=(DATA/f['image_path']).read_bytes();assert hashlib.sha256(data).hexdigest()==f['sha256']
        r=await extract(SourceDocument(source_id=f['fixture_id'],source_type=f['source_type']),data,f['fixture_id']+'.png')
        extracted[f['fixture_id']]=r
        actual=[{k:o.get(k) for k in FIELDS} for o in r['observations']]
        expected=[{k:o.get(k) for k in FIELDS} for o in lookup[f['fixture_id']]['observations']]
        results.append(dict(fixture_id=f['fixture_id'],quality_expected=f['quality_expected'],quality_actual=r['quality']['status'],quality_pass=r['quality']['status']==f['quality_expected'],replay_contract_pass=actual==expected,expected_rows=len(expected),actual_rows=len(actual),all_unconfirmed=all(not o['confirmed'] for o in r['observations']),extraction_kind=r['source']['metadata'].get('extraction_kind'),coverage=r['source']['metadata'].get('source_coverage')))
      # Valid arbitrary images and equivalent pixels with changed encodings must never replay.
      original=(DATA/'images/bottle-metformin-daily.png').read_bytes();im=Image.open(io.BytesIO(original))
      variants=[]
      for kind in ['metadata-reencoded','jpeg-reencoded','unknown-pixels']:
        out=io.BytesIO()
        if kind=='metadata-reencoded':
          info=PngImagePlugin.PngInfo();info.add_text('not_a_fixture','independently altered encoding');im.save(out,format='PNG',pnginfo=info)
        elif kind=='jpeg-reencoded':im.convert('RGB').save(out,format='JPEG')
        else:Image.new('RGB',(700,500),'#d2dfd2').save(out,format='PNG')
        r=await extract(SourceDocument(source_id=kind),out.getvalue(),'bottle-metformin-daily.png')
        variants.append(dict(id=kind,observations=len(r['observations']),abstained=not r['observations'],quality=r['quality']['status']))
      pairs=[]
      for cid,a,b,expected in PAIRS:
        sources=[];observations=[]
        for i,fid in enumerate([a,b]):
          # Extraction receipts bind source and observation identities. Construct the
          # final source ID before extraction instead of rewriting signed provenance.
          fixture=next(f for f in manifest['fixtures'] if f['fixture_id']==fid)
          data=(DATA/fixture['image_path']).read_bytes()
          r=await extract(SourceDocument(source_id=f'{cid}-{i}',source_type=fixture['source_type']),data,fid+'.png')
          sources.append(SourceDocument.model_validate(r['source']))
          for raw in r['observations']:
            o=MedicationObservation.model_validate(raw);o.confirmed=True
            observations.append(o)
        r=await reconcile(ReconcileRequest(sources=sources,observations=observations,terminology_mode='demo'))
        actual=sorted(set(f['type'] for f in r['discrepancies']));expected=sorted(expected)
        pairs.append(dict(id=cid,sources=[a,b],expected=expected,actual=actual,passed=actual==expected))
    output=dict(date='2026-12-01',provider='mock',paid_inference_calls=0,scope='Exact known-image fixture replay and downstream pipeline contract; NOT measured image recognition',dataset=dict(images=len(results),mock_supported_images=sum(g['expected_readable'] for g in gold['cases']),mock_abstention_images=sum(not g['expected_readable'] for g in gold['cases']),future_vision_legible_images=sum(g.get('future_vision_gold',{}).get('readability')=='legible' for g in gold['cases']),all_synthetic=True,manually_curated=True),metrics=dict(replay_contract_cases=sum(r['replay_contract_pass'] for r in results),quality_expectations_passed=sum(r['quality_pass'] for r in results),all_unconfirmed_cases=sum(r['all_unconfirmed'] for r in results),unknown_image_abstentions=sum(v['abstained'] for v in variants),unknown_images=len(variants),end_to_end_pairs_passed=sum(p['passed'] for p in pairs),end_to_end_pairs=len(pairs)),image_cases=results,unknown_images=variants,end_to_end_cases=pairs,vision_accuracy={'status':'NOT_MEASURED','reason':'This module measures mock fixture replay only. Actual local OCR is evaluated separately; fixture transcripts are canned annotations, not model predictions.'},limitations=['Synthetic rendered conditions are controlled, not real patient photography.','Gold annotations were manually specified and visually reviewed, not clinician validated.','Replay transcript matches cannot estimate extraction accuracy.','Quality gates remain heuristics; hosted runtime replays curated quality annotations rather than running Python image statistics.','Offline identity uses a limited labeled vocabulary. Live RxNorm is evaluated separately.'])
    (ROOT/'evaluation/results/offline-vision-contract.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({k:v for k,v in output.items() if k not in ['image_cases','end_to_end_cases']},indent=2))
    failed=[r for r in results if not r['quality_pass'] or not r['replay_contract_pass']]+[p for p in pairs if not p['passed']]
    for f in failed:print('FAIL',json.dumps(f))
    if failed:raise SystemExit(1)
if __name__=='__main__':asyncio.run(evaluate())
