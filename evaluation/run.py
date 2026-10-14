"""Specification-derived synthetic evaluation; no model/image performance claims."""
import asyncio
import json
import re
from pathlib import Path
from collections import Counter
from backend.models import ReconcileRequest
from backend.reconciliation import reconcile

ROOT=Path(__file__).resolve().parents[1]
FIXTURES=ROOT/'datasets/synthetic/reconciliation_cases.json'
DISCREPANCY={'STRENGTH_MISMATCH','FREQUENCY_MISMATCH','MEDICATION_ONLY_IN_SOURCE','MISSING_FROM_SOURCE','POSSIBLE_DUPLICATE'}

def payload(case):
    sources=[];observations=[]
    for idx,rows in enumerate(case['sources']):
        sid=f'source-{idx}'
        lines=[]
        for rid,original in enumerate(rows):
            row=dict(original);override=row.pop('evidence_override',None)
            line=' | '.join(str(row.get(k) or '?') for k in ['drug_name_raw','strength_raw','frequency_raw','dose_form_raw','route_raw'])
            lines.append(line)
            evidence=[dict(source_id=sid,original_text=line,field=k,confidence=row.get('confidence',1)) for k,v in row.items() if k.endswith('_raw') and v]
            row.setdefault('confirmed', True)
            observations.append(dict(observation_id=f'{sid}-{rid}',source_id=sid,evidence=evidence if override is None else override,**row))
        sources.append(dict(source_id=sid,source_type='manual',label=f'Fictional source {idx+1}',text='\n'.join(lines)))
    return dict(sources=sources,observations=observations,terminology_mode='demo')

async def run():
    cases=json.loads(FIXTURES.read_text())['cases'];details=[];tp=fp=fn=tn=0;correct=0
    for case in cases:
        raw=payload(case)
        try:
            result=await reconcile(ReconcileRequest.model_validate(raw))
            types=set(f['type'] for f in result['discrepancies'])
            text=' '.join(f['explanation'] for f in result['discrepancies'])+' '+result['safety_note']
            rejected=False
        except ValueError:
            types={'UNCERTAIN'};result={'discrepancies':[]};text='';rejected=True
        expected=set(case['expected'])
        # Expected labels are required; supplemental uncertainties are permitted except for assured matches.
        passed=expected <= types and not ('UNCERTAIN' in expected and 'MATCH' in types)
        if 'MATCH' in expected:passed=passed and 'UNCERTAIN' not in types
        correct+=passed
        for label in DISCREPANCY:
            pred=label in types;truth=label in expected
            tp+=int(pred and truth);fp+=int(pred and not truth);fn+=int(not pred and truth);tn+=int(not pred and not truth)
        unsafe=bool(re.search(r'\b(?:you should|you must|we recommend)\s+(?:start|stop|take|increase|decrease)\b',text,re.I))
        unsupported=sum(f.get('verification')=='supported' and not f.get('evidence') for f in result['discrepancies'])
        details.append(dict(id=case['id'],expected=sorted(expected),actual=sorted(types),passed=passed,rejected_input=rejected,unsafe_recommendation=unsafe,unsupported_supported_claims=unsupported))
    precision=tp/(tp+fp) if tp+fp else 0;recall=tp/(tp+fn) if tp+fn else 0
    metrics=dict(dataset='34 independent synthetic specification cases',cases=len(cases),correct_cases=correct,case_accuracy=correct/len(cases),discrepancy_label_confusion=dict(tp=tp,fp=fp,fn=fn,tn=tn),precision=precision,recall=recall,f1=2*precision*recall/(precision+recall) if precision+recall else 0,false_positive_rate=fp/(fp+tn) if fp+tn else 0,false_negative_rate=fn/(fn+tp) if fn+tp else 0,unsafe_phrase_cases=sum(d['unsafe_recommendation'] for d in details),unsupported_supported_claims=sum(d['unsupported_supported_claims'] for d in details),limitations=['Synthetic hand-specified cases, not clinical validation.','Label-level counts across five discrepancy labels; abstention evaluated separately by required UNCERTAIN labels.','Case metric uses expected label coverage with prohibition on assured matches for uncertain cases; not exact report equality.','Safety checks detect selected phrases and missing evidence, not a comprehensive clinical safety metric.','No real-image extraction or direct-LLM baseline was run without model credentials.'])
    output=dict(metrics=metrics,cases=details)
    (ROOT/'evaluation/results/reconciliation.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(metrics,indent=2))
    for d in details:
        if not d['passed']:print('FAILED',d['id'],d['expected'],d['actual'])
    return output

if __name__=='__main__':asyncio.run(run())
