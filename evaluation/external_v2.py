"""Score only visually annotated, hash-verified downloaded originals. Never score pending rows."""
import asyncio,json,hashlib,re,subprocess
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
from backend.extractors import LocalOCRMedicationExtractor
from backend.models import SourceDocument
from backend.ocr import tesseract_binary
ROOT=Path(__file__).resolve().parents[1]
def norm(v):return re.sub(r'\s+','',(v or '').casefold())
async def run():
 manifest=ROOT/'datasets/external-v2/manifest.json';m=json.loads(manifest.read_text());cases=[];missing=[]
 for row in m['cases']:
  if row['annotation_status']!='visually_reviewed':continue
  path=ROOT/'local-data/external-v2'/row['image_path']
  if not path.exists():
   missing.append(row['case_id']);continue
  data=path.read_bytes()
  if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Downloaded image hash changed')
  result=await LocalOCRMedicationExtractor().extract(SourceDocument(source_id=row['case_id']),data,'JPEG')
  target=row['visible_fields'];pred=[o.model_dump() for o in result.observations];transcript=norm(result.metadata.get('ocr_text',''))
  cases.append({'case_id':row['case_id'],'split':row['split'],'targets':target,'transcript_hits':sum(norm(v) in transcript for v in target.values()),'structured_hits':sum(any(norm(o.get(k))==norm(v) for o in pred) for k,v in target.items()),'target_fields':len(target),'predicted_records':len(pred),'abstained':not pred,'negative_control':row.get('negative_control',False),'negative_control_passed':not pred if row.get('negative_control') else None,'predicted_fields':[{k:o.get(k) for k in ['drug_name_raw','strength_raw']} for o in pred],'ocr_transcript':result.metadata.get('ocr_text','')})
 binary=tesseract_binary()
 if not binary:raise SystemExit('Install local Tesseract English data before running this OCR evaluation.')
 engine=subprocess.check_output([binary,'--version'],timeout=10,text=True).splitlines()[0]
 result={'engine':engine,'language':'eng','quality_gate_applied':False,'missing_reviewed_images':missing,'generated_at':datetime.now(timezone.utc).isoformat(),'manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),'provider':'local_ocr','psm':6,'scope':'Small materialized subset only; 50-image target is incomplete. Page-based split provisional, NOT a leakage-safe or clinical heldout benchmark.','summary':{'candidate_originals':len(m['cases']),'download_verified':sum(r['download_status']=='verified' for r in m['cases']),'download_failed':sum(r['download_status']=='failed' for r in m['cases']),'visually_reviewed':sum(r['annotation_status']=='visually_reviewed' for r in m['cases']),'evaluated_images':len(cases),'split_candidates':dict(Counter(r['split'] for r in m['cases'])),'target_fields':sum(c['target_fields'] for c in cases),'transcript_hits':sum(c['transcript_hits'] for c in cases),'structured_hits':sum(c['structured_hits'] for c in cases),'abstentions':sum(c['abstained'] for c in cases)},'cases':cases,'association_accuracy':{'status':'NOT_MEASURED','reason':'No independently annotated full multi-record association gold; partial-field hits do not measure association correctness.'},'human_corrections':{'status':'NOT_MEASURED','reason':'No human usability study; human-assisted fields never counted as OCR success.'}}
 result['by_split']={split:{'evaluated_images':sum(c['split']==split for c in cases),'target_fields':sum(c['target_fields'] for c in cases if c['split']==split),'transcript_hits':sum(c['transcript_hits'] for c in cases if c['split']==split),'structured_hits':sum(c['structured_hits'] for c in cases if c['split']==split)} for split in ['development','test']}
 (ROOT/'evaluation/results/external-v2.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['summary']))
if __name__=='__main__':asyncio.run(run())
