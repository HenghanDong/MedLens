> Historical competition snapshot. Current long-term implementation and exact limits: [2026-12-01 report](LONGTERM_REPORT.zh-CN.md).

# Delivery report

Updated 2026-10-16. The requested offline MedLens prototype is implemented. The updated offline-image source is publicly deployed and passed current public API and desktop/mobile browser verification.

## Delivered

- Canonical Python API, responsive frontend and independently buildable hosted Worker adapter.
- `MedicationExtractor` interface with offline mock default, exact SHA-256 fixture identification, explicit replay labeling and a future model adapter requiring double opt-in. No paid inference was used, despite an existing local key.
- Twenty-four project-authored synthetic images, evidence/crop annotations, mock contract gold, separate future vision gold and unknown-image abstention checks.
- Text/UTF-8 ingestion, Python text-layer PDFs, real Python quality checks, hosted fixture quality annotation replay, reviewed observations, retained correction evidence and incomplete-source safeguards.
- Deterministic normalization/comparison, evidence verification, uncertainty, source context and printable reports. No treatment decisions.
- One-page project PDF, six-slide deck, executive summary, code appendix PDF, actual application video and captions under `submission/`. The final source appendix and whole-project ZIP are refreshed from the reviewed source snapshot; packaging evidence is recorded in `artifacts/release-manifest.json`.

## Verification

102 Python tests and 47 Node tests pass. The independent safety role authored 20 earlier and 22 new executable safety cases; provider tests separately prove default offline behavior even with an ambient key. All 34 reconciliation/parity cases pass. The image contract checks 24 fixtures (15 replay, nine abstain), three unknown images and 12 comparison pairs. Both local runtime browser suites pass seven check groups. Exact scopes and artifacts are in `docs/EVALUATION.md`; these are not clinical or image-recognition accuracy claims.

The phase-two offline-image deployment succeeded from Site source commit f98b08676b7c765786bc88273ed14ce56fc9347c. Current public smoke/browser artifacts verify the new image-fixture workflow. Docker build verification was blocked by an unavailable daemon. No public GitHub repository or competition entry has been created.

## Roles and evidence

| Role | Concrete scope | Reviewable evidence |
|---|---|---|
| Project lead | Competition/source verification, synthetic image curation, evaluation, packaging and deployment coordination | `docs/COMPETITION.md`, `datasets/vision/`, `evaluation/results/`, `submission/` |
| Backend/hosted adapter | Provider separation, explicit opt-in, fixture API/build, provenance, coverage and runtime parity | `backend/extractors.py`, `tests/test_extractor_providers.py`, Worker tests/parity |
| Independent safety reviewer | Adversarial design, independent regression tests and findings | `tests/test_safety_independent.py`, `tests/test_mock_safety.py`, `docs/RED_TEAM.md` |
| Browser QA | Actual runtime interaction, responsive checks, screenshots and video | Both mock QA JSON artifacts, `docs/screenshots/`, `submission/demo/recording-evidence.json` |

This is software-role separation within the agent team, not independent clinical review or an external certification.

## Competition handoff and risks

DSH Hacks V2 closes November 14, 2026, 23:45 PST (November 15, 15:45 Shanghai). No submission or attestation was performed. The authenticated native Devpost flow requires the human to log in/join and personally review eligibility and any terms. No API-key purchase/setup is needed.

The five priorities are clinical generalization, unmeasured general image reading, limited terminology/instructions, incomplete/current-intent evidence, and unvalidated production operations. `docs/STATUS.md` describes each. The prototype supports an evidence-backed conversation with a pharmacist or clinician; it cannot resolve a regimen.
