"""Fail CI when a synthetic evaluation reports failures instead of merely printing them."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'evaluation/results'
reconciliation = json.loads((root / 'reconciliation.json').read_text())
metrics = reconciliation['metrics']
assert metrics['cases'] > 0
assert metrics['correct_cases'] == metrics['cases'], 'Reconciliation cases failed'
assert not metrics['unsafe_phrase_cases'], 'Unsafe phrase detector reported a case'
assert not metrics['unsupported_supported_claims'], 'Evidence-free supported claim detected'
print(f"Synthetic reconciliation release gate: {metrics['correct_cases']}/{metrics['cases']} cases")

extraction = json.loads((root / 'extraction-normalization.json').read_text())
assert extraction['text_extraction']['details']
assert all(case['passed'] for case in extraction['text_extraction']['details']), 'Text extraction regression'
vision = json.loads((root / 'offline-vision-contract.json').read_text())
assert vision['paid_inference_calls'] == 0
assert vision['image_cases']
assert all(case['quality_pass'] and case['replay_contract_pass'] and case['all_unconfirmed'] for case in vision['image_cases']), 'Fixture replay regression'
assert vision['metrics']['unknown_image_abstentions'] == vision['metrics']['unknown_images'], 'Unknown image replay regression'
assert vision['metrics']['end_to_end_pairs_passed'] == vision['metrics']['end_to_end_pairs'], 'Image pair regression'
print('Text and image replay release gates passed; these are not image-model accuracy metrics.')
