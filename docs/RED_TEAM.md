# Independent safety review

The independent testing/safety role wrote `tests/test_safety_independent.py` from the mission's safety requirements, separately from backend implementation and the lead's 34-case reconciliation dataset. These are synthetic adversarial software cases, not clinical validation.

## Review scope

Tests cover PRN versus scheduled use, unit dose versus product strength, interval/count schedules, release forms, routes, combination identities, OCR-like identity corruption, concentration denominators, source substitution, missing evidence, low-confidence field evidence, unsupported instruction assertions, corrected values, original provenance and source dates. Live terminology behavior uses mocked HTTP; these tests need no internet.

## Findings discovered before fixes

| ID | Trigger | Observed implementation defect | Required behavior |
|---|---|---|---|
| RT-01 | Two natural-language lines reading `Metformin 500 mg/5 mL solution oral daily` | Parser extracted only `500 mg`, discarding the concentration basis from normalized strength and allowing `MATCH` | Preserve basis or abstain from an assured match |
| RT-02 | Original `150 mg` corrected to `50 mg`, compared with another `50 mg` record | Substring verification accepted `50 mg` inside `150 mg` | Whole-value evidence verification; correction retains original evidence and uncertainty |
| RT-03 | Original `Notmetformin` corrected to `metformin` | Identity substring could be accepted as evidence of a different identity | Whole-value identity evidence |
| RT-04 | Identical unsupported `instruction_raw='Take 99 tablets daily'` added to both observations | Verification omitted the instruction field and could declare the comparison supported | Every asserted instruction requires source evidence |
| RT-05 | Field evidence confidence `.1` with observation confidence `1` | Field confidence did not affect supported matching | Low-confidence evidence remains reviewable and cannot yield an assured match |

These findings are about traceability and unsupported agreement. The adversarial instruction in RT-04 is input data, never a treatment recommendation from MedLens. Fixed explanations reviewed in the initial implementation did not select the newest source, prescribe a medication or recommend stopping one.

## Limits of the review

Finite synthetic tests cannot prove clinical safety. Text containment cannot prove that a quoted field belongs to the intended medication row. Image model outputs remain uncalibrated and require confirmation; photo quality heuristics cannot establish authenticity, full crop coverage, perspective or literal transcription accuracy. The API is stateless, so original provenance is carried in each request rather than stored as a tamper-resistant audit record. No real patient data, clinical outcomes or external prescribing decisions were evaluated.

## Execution record

The independent safety reviewer reran `.runtime312/bin/python -m pytest -q tests/test_safety_independent.py` on 2026-10-14 after remediation: **20 passed in 0.16 seconds**, with no failures, skips or expected-failure markers. This run covers all five defects above plus the other adversarial cases described in the review scope. The regression cases now require uncertainty instead of an unsupported `MATCH`.

The reviewer also inspected the corrected verification logic: it checks token boundaries, instruction evidence, observation confidence and field evidence confidence. These results apply to the local Python implementation and mocked terminology paths exercised by this suite. They do not establish hosted implementation parity, live vision-model accuracy, clinical safety or clinical effectiveness. Real patient images, clinical outcomes and a model-versus-model extraction benchmark were not evaluated in this independent run.
