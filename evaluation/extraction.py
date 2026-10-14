"""Narrow synthetic transcription parsing metrics; never report as OCR/VLM metrics."""
import asyncio,json
from pathlib import Path
from backend.models import SourceDocument,MedicationObservation
from backend.extraction import text_observations
from backend.normalization import TerminologyService
ROOT=Path(__file__).resolve().parents[1]
async def main():
    cases=json.loads((ROOT/'datasets/synthetic/extraction_cases.json').read_text())['cases']
    fields=['drug_name_raw','strength_raw','frequency_raw','dose_form_raw','route_raw'];correct={f:0 for f in fields};present=0;expected_present=0;details=[]
    for i,c in enumerate(cases):
        observations=text_observations(SourceDocument(source_id=str(i),text=c['text']))
        actual=observations[0].model_dump() if len(observations)==1 else {}
        for f in fields:correct[f]+=actual.get(f)==c['expected'].get(f);present+=bool(actual.get(f));expected_present+=bool(c['expected'].get(f))
        details.append(dict(text=c['text'],passed=all(actual.get(f)==c['expected'].get(f) for f in fields)))
    names=[('metformin','metformin'),('Glucophage','metformin'),('atorvastatin','atorvastatin'),('Lipitor','atorvastatin'),('lisinopril','lisinopril'),('Prinivil','lisinopril'),('amlodipine','amlodipine'),('Norvasc','amlodipine'),('omeprazole','omeprazole'),('Prilosec','omeprazole'),('acetaminophen','acetaminophen'),('Tylenol','acetaminophen'),('aspirin','aspirin'),('levothyroxine','levothyroxine'),('Metfornin',None),('mystery',None),('metformin XR',None),('metformin / sitagliptin',None)]
    normalization=[]
    for name,expected in names:
        n=await TerminologyService('demo').normalize(MedicationObservation(source_id='n',drug_name_raw=name))
        normalization.append(dict(name=name,expected=expected,actual=n.ingredient,status=n.ambiguity_status,passed=n.ingredient==expected))
    resolvable=[d for d in normalization if d['expected'] is not None]
    result=dict(text_extraction=dict(cases=len(cases),field_exact_accuracy={f:correct[f]/len(cases) for f in fields},structured_field_completeness=present/(len(cases)*len(fields)),expected_nonempty_fields=expected_present,observed_nonempty_fields=present,details=details),demo_normalization=dict(cases=len(names),resolvable_cases=len(resolvable),top1_accuracy_on_resolvable=sum(d['passed'] for d in resolvable)/len(resolvable),correct_behavior_including_abstention=sum(d['passed'] for d in normalization)/len(names),unresolved_rate=sum(d['status']!='resolved' for d in normalization)/len(names),ambiguity_rate=sum(d['status']=='ambiguous' for d in normalization)/len(names),details=normalization),limitations=['Text examples are tiny manually specified parser cases; no image extraction accuracy is estimated.','Demo normalization tests the curated fixture vocabulary, not full RxNorm normalization accuracy.','Nonempty-field completeness measures availability, not clinical completeness.','No direct multimodal-LLM comparison was run without credentials.'])
    (ROOT/'evaluation/results/extraction-normalization.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k=='limitations' or k.endswith('extraction') or k.endswith('normalization')},indent=2))
asyncio.run(main())
