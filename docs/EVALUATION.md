# Current evaluation — 2026-12-03

See [the v0.3 Chinese report](V03_REPORT.zh-CN.md) for the current functional scope and verification. The October snapshot below is historical.

- Local OCR actually ran on 24 synthetic development images; 18 legible cases yielded 16 exact case-field matches. Names 20/25, strength 19/23, frequency 18/22. Six partial/unreliable cases are stress observations, outside legible-field denominators. This is not a held-out or clinical benchmark.
- Three licensed public photos: transcript 2/4 visible name/strength targets, structured provider 0/4, full API 0/4, requests 3/3 complete, loose-pill negative 1/1 abstain. This is an explicit real-world limitation, not a passing extraction accuracy result. See `real-images-smoke.json`.
- Independent deterministic safety evaluation 16/16: 12 risk cases and 4 agreement controls; false assured matches 0/12. See `longterm-safety.json`.
- Canonical v0.3 regression suite: 243 passed; frozen Worker: 47 passed. See `v03-python-tests.txt`, `v03-worker-tests.txt` and `v03-local-smoke.json`. Local OCR/layout and independent human-review adversarial checks are included. Browser recovery tests are described in BROWSER_QA.md.
- The v0.3 real-image expansion and incomplete download/annotation denominators are documented separately in [EVALUATION_V2.md](EVALUATION_V2.md); a 50-entry candidate manifest is not 50 evaluated images.
- Mock replay 24/24, unknown abstention 3/3, pairs 12/12, core 34/34 and legacy parity 34/34 remain software contracts, not recognition accuracy.

## Historical October evaluation


Updated 2026-10-16. These are synthetic software and fixture-replay checks, not clinical or image-recognition validation. A local API key exists but was not used; no paid inference ran. The user's offline instruction governs this phase.

| Check | Observed result | Evidence |
|---|---|---|
| Python tests | 102 passed; includes 20 original independent safety tests and 22 new independent mock-safety tests | `evaluation/results/python-tests.txt`, `tests/` |
| Hosted JavaScript tests | 47 passed | `evaluation/results/hosted-tests.txt` |
| Reconciliation benchmark | 34/34 expected-label cases | `evaluation/results/reconciliation.json` |
| Hosted/Python parity | 34/34 exact label sets, counts and input-rejection behavior | `evaluation/results/hosted-parity.json` |
| Image pipeline contract | 24 fixtures: 15 supported replays, 9 abstentions; 24 quality expectations; 3/3 unknown-image abstentions; 12/12 comparison pairs | `evaluation/results/offline-vision-contract.json` |
| Text extraction | 12 cases, all five raw fields exactly match; 58 expected populated fields recovered out of 60 possible slots | `evaluation/results/extraction-normalization.json` |
| Demo terminology | 14/14 resolvable names correct; 4/4 unresolved names abstain | Same extraction/normalization artifact |
| Historical live RxNorm smoke | Three known identities resolve; one misspelling remains a candidate | `evaluation/results/rxnorm-live.json` |
| Current local browser QA | Seven check groups pass on each runtime; no uncaught browser errors | `docs/screenshots/mock-qa-results.json`, `hosted-mock-qa-results.json` |

The 34-case benchmark has TP14, FP0, FN0 and TN156 across five discrepancy labels: precision, recall and F1 are 1.0 on that fixture set. Its expected-label criterion allows supplemental uncertainty and is not exact report equality. The separate parity check compares runtime label sets and counts exactly. Zero selected unsafe-phrase/missing-evidence detections are narrow sample checks, not proof of general safety.

The text population rate of 58/60 (96.7%) reflects two deliberately missing fields, not extraction errors. Exact parsing on these 12 examples does not establish general document accuracy. The 18 demo names test a curated vocabulary, not the breadth of RxNorm.

## Image claims and gold separation

`datasets/vision/manifest.json` is the mock provider's explicit replay contract, checked by exact uploaded SHA-256. Its 15 supported images and nine abstentions measure deterministic replay, quality routing, unconfirmed observations, evidence, and downstream reconciliation. They **do not measure perception**. The hosted quality result is an explicitly disclosed known-fixture annotation replay; Python runs actual Pillow heuristics.

The future vision gold contains 18 legible targets. Its scope intentionally differs from mock support: an image can be legible to a future model while the mock adapter abstains because it has no canned replay. Do not score mock support as vision accuracy or collapse those gold definitions. Annotation curation and synthetic origins are documented in `docs/DATA.md`.

No real-model image extraction, OCR accuracy benchmark, direct multimodal-LLM baseline, real patient record evaluation, or clinician outcome study was run. Credentials are not a missing prerequisite for the requested offline deliverable; inference was deliberately disabled.

## Browser and deployment scope

Both current local runtimes passed actual fixture file downloads/uploads, evidence retention through edits, reconfirmation, result provenance, unknown-image abstention, mobile overflow checks, and prevention of uploads when health reports a nonmock provider. The updated offline-image release was deployed on2026-10-16. Fresh public API smoke and seven browser check groups passed; `deployment-smoke.json` and `hosted-mock-qa-results.json` identify the actual public URL. The older text-release results are not used as evidence for this update.

Reproduce with the README commands: Python tests, `evaluation.run`, `evaluation.extraction`, `evaluation.vision`, Node tests and the parity runner. Docker daemon-based build verification remains unavailable and is outside these pass counts.
