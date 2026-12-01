# Long-term upgrade: independent regression review

Reviewed 2026-12-01. This is a software safety review using fictional records. It is not pharmacist review, clinical validation, or a security certification.

## Findings reproduced and fixed

1. **Partial text parsing could assert absence.** One parsed medication line plus an unreadable/unparsed second line caused the old parser to mark a source complete. The source now records unparsed nonempty lines and incomplete coverage. Regression: `test_partly_parsed_document_cannot_establish_absence`.
2. **New medication-use fields could be ignored by comparison.** An intermediate build accepted dose, duration and regimen fields while still matching only the older fields. Independent tests reproduced false matches for one versus two tablets, missing dose, different duration and conditional instructions. The engine now separately compares supported unit/volume doses and durations, and requires review for unsupported or complex instructions. Product strength stays separate from amount administered.
3. **Generated strings could validate themselves as image evidence.** The old verifier accepted empty-source image quotations based solely on evidence strings. The verifier now rejects model evidence and requires server-issued image provenance with an immutable original observation ledger and OCR anchors (or explicitly identified synthetic fixtures).
4. **An edited strength could borrow another medication's quote from the same text source.** A Metformin strength changed from 500 mg to 81 mg could borrow the Aspirin row's 81 mg evidence and produce MATCH. This was reproduced independently. Text evidence now requires the observation's medication name to co-occur in the quoted text; image edits must match the signed original observation ledger. Regression: `test_strength_cannot_borrow_another_medication_row_in_the_same_source`.

## Exact independent checks

- `python -m pytest tests/test_longterm_safety.py -q`: **21 passed** when run after the fixes. Includes dose/strength separation, missing dose, duration/regimen differences, missing/foreign evidence, partial document coverage, generated image evidence, text-row borrowing, invalid binary-as-text input, and six signed-receipt tamper variants.
- `python -m evaluation.longterm`: **16/16 cases passed**, including **12 risk cases** and **4 agreement controls**. False assured matches: **0/12** risk cases. Missed control matches: **0/4**. Selected unsafe recommendation phrases: **0/16**. Exact results: `evaluation/results/longterm-safety.json`.
- These figures concern hand-authored deterministic software cases. They are not real-image recognition accuracy, outcome measurements, population estimates, or proof that all unsafe outputs are prevented.

## Remaining limits

- An OCR anchor proves which machine transcript and image region a value came from; OCR can still be wrong. Confidence is an engine heuristic, not a medical probability.
- Text quote containment and name co-occurrence do not establish full semantic support, especially when a line contains multiple medications or negations. Model evidence is deliberately not promoted to trusted image evidence.
- Evidence receipts provide integrity within one server process. They do not authenticate packaging or documents. Process restarts require image re-extraction; a future multi-process service needs deliberate receipt-key lifecycle design.
- Manual text is user-supplied evidence. The server cannot certify that it faithfully transcribes an image or represents a complete medication list.
- Tapering, as-needed indications, conditional schedules, complex timing and unsupported dose units require human review. Agreement only concerns fields the software actually checks.
- No private patient data was used; no clinical review or human usability study was performed. Such studies and licensed independently captured real-world images remain future evaluation work.
