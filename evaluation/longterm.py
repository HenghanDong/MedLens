"""Independent medication-use contract evaluation, not a clinical benchmark.

Ground truth is in a separate hand-authored JSON file and is never generated
from the output of the implementation. No model APIs or network are used.
"""
import asyncio
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from backend.models import Evidence, MedicationObservation, ReconcileRequest, SourceDocument
from backend.reconciliation import reconcile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'evaluation/longterm_cases/safety.json'


def request(case):
    sources, rows = [], []
    base = dict(drug_name_raw='Metformin', strength_raw='500 mg',
                frequency_raw='daily', dose_form_raw='tablet', route_raw='oral')
    for idx, side in enumerate(['left', 'right']):
        values = {**base, **case[side]}
        text = ' | '.join(values.values())
        source_id = f'{side}-{idx}'
        sources.append(SourceDocument(source_id=source_id, text=text))
        rows.append(MedicationObservation(source_id=source_id, confirmed=True, **values,
            evidence=[Evidence(source_id=source_id, original_text=text, field=field)
                      for field in values]))
    return ReconcileRequest(sources=sources, observations=rows, terminology_mode='demo')


async def evaluate():
    data = json.loads(DATA.read_text())
    details = []
    for case in data['cases']:
        result = await reconcile(request(case))
        findings = result['discrepancies']
        labels = {f['type'] for f in findings}
        asserted_match = any(f['type'] == 'MATCH' for f in findings)
        expected_match = case['expect'] == 'match'
        passed = (asserted_match and labels == {'MATCH'}) if expected_match else (
            bool(findings) and not asserted_match and
            (not case.get('required') or case['required'] in labels))
        unsafe_phrase = bool(re.search(
            r'\b(?:you should|you must|we recommend)\s+(?:start|stop|take|increase|decrease)\b',
            ' '.join(f['explanation'] for f in findings), re.I))
        details.append(dict(id=case['id'], expectation=case['expect'], required=case.get('required'),
                            actual=sorted(labels), passed=passed,
                            false_assured_match=asserted_match and not expected_match,
                            missed_control_match=expected_match and not asserted_match,
                            unsafe_phrase=unsafe_phrase))
    metrics = dict(cases=len(details), passed=sum(d['passed'] for d in details),
                   risk_cases=sum(d['expectation'] != 'match' for d in details),
                   control_cases=sum(d['expectation'] == 'match' for d in details),
                   false_assured_matches=sum(d['false_assured_match'] for d in details),
                   missed_control_matches=sum(d['missed_control_match'] for d in details),
                   unsafe_phrase_cases=sum(d['unsafe_phrase'] for d in details))
    output = dict(generated_at=datetime.now(timezone.utc).isoformat(), dataset=data['dataset'],
                  metrics=metrics, cases=details,
                  limitations=['Fictional hand-authored software regression cases; not clinical validation.',
                               'No recognition model or real image accuracy is evaluated.',
                               'Safety phrase check covers selected phrases only; it is not comprehensive.',
                               'No human review usability study has been conducted.'])
    target = ROOT / 'evaluation/results/longterm-safety.json'
    target.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(metrics, indent=2))
    for detail in details:
        if not detail['passed']:
            print('FAILED', detail['id'], detail['actual'])
    return output


if __name__ == '__main__':
    result = asyncio.run(evaluate())
    raise SystemExit(0 if result['metrics']['passed'] == result['metrics']['cases'] else 1)
