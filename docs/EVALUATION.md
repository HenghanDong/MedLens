# Evaluation

Verified 2026-10-14. All results concern a research prototype using synthetic data; they do not establish clinical accuracy or readiness.

| Check | Observed result | Evidence |
|---|---|---|
| Python tests | 66 passed, including 20 independent safety tests | `backend/tests/`, `tests/test_safety_independent.py` |
| Hosted JavaScript tests | 43 passed | `sites/medlens/worker/core.test.mjs` |
| Reconciliation benchmark | 34/34 expected-label cases passed | `evaluation/results/reconciliation.json` |
| Hosted/Python parity | 34/34 exact discrepancy label sets, counts, and rejection behavior | `evaluation/results/hosted-parity.json` |
| Text extraction | 12/12 cases; all five evaluated raw fields exactly matched expectations | `evaluation/results/extraction-normalization.json` |
| Demo normalization | 14/14 resolvable names correct; 4/4 unresolved names abstained | `evaluation/results/extraction-normalization.json` |
| Live RxNorm | Four network checks succeeded: three identities resolved; one approximate query remained a candidate requiring confirmation | `evaluation/results/rxnorm-live.json` |
| Public deployment | Health, demo comparison, text extraction, and invalid-input smoke checks passed | `evaluation/results/deployment-smoke.json` |
| Browser QA | Desktop/mobile flow, confirmation, editing, filters, evidence, error recovery, and keyboard focus passed; no uncaught JavaScript errors | `docs/screenshots/qa-results.json` |

Across five discrepancy labels, the 34-case benchmark recorded TP=14, FP=0, FN=0, TN=156: precision, recall, and F1 were 1.0 on these fixtures. Expected-label coverage permits supplemental uncertainty; this is not exact report equality. The separate parity check compares exact label sets and counts across runtimes. Neither metric estimates performance on patient records.

Text cases contained 58 expected populated fields out of 60 possible slots. All 58 were recovered; the two intentionally missing fields remained absent. The 96.7% population rate measures available information, not extraction accuracy or clinical completeness. Demo normalization covers a small curated vocabulary: 18 names, 14 resolvable and four deliberate abstentions. Four live RxNorm queries are connectivity and gating checks, not an accuracy benchmark.

Image quality checks used synthetic photo fixtures. Vision response handling used mocks. No credential-backed image extraction, real-image accuracy study, clinician assessment, or direct multimodal-LLM baseline was run because no model API key was supplied. Selected unsafe-phrase and missing-evidence checks found zero cases, but do not prove comprehensive safety.

The public hosted adapter supports pasted text and UTF-8 text files. It explicitly abstains on image/PDF reading and shows that limitation before upload. The local Python implementation includes PDF text extraction and an optional credential-backed vision path. Python screenshots are preserved separately under `docs/screenshots/python/`; public browser screenshots and QA results describe the deployed adapter.

Reproduce the deterministic checks from the repository root:

```
.runtime312/bin/python -m pytest backend/tests tests -q
.runtime312/bin/python -m evaluation.run
node --test sites/medlens/worker/core.test.mjs
MEDLENS_PYTHON=.runtime312/bin/python node scripts/verify-hosted-parity.mjs
```

Runtime setup is documented in the repository README. Docker verification is recorded separately when available; it is not included in the pass counts above.
