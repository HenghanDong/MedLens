# Data inventory and scope

Updated 2026-10-16. Public demonstrations use project-authored fictional records and rendered images only. No patient records, credentialed clinical corpus, external pill imagery or paid image inference were used.

## Adopted synthetic data

| Artifact | Purpose and limits |
|---|---|
| `datasets/synthetic/reconciliation_cases.json` | 34 specification-derived comparison fixtures; development/regression evaluation, not clinical generalization |
| `datasets/synthetic/extraction_cases.json` | 12 literal text parser cases; 58 populated fields out of 60 slots |
| `datasets/synthetic/images/` | Earlier clear/blur/low-resolution quality fixtures |
| `datasets/vision/images/` | 24 rendered bottle, package and document fixtures, with blur, glare, cropping, rotation, perspective, low resolution and text ambiguity variants |
| `datasets/vision/manifest.json` | Exact SHA-256 mock replay contract, field quotes, image/crop references and quality labels; 15 supported replays and nine abstentions |
| `datasets/vision/gold.json` | Independently specified expected contract/pipeline outcomes used by evaluation |
| `datasets/vision/future_vision_gold.json` | Future vision targets: 18 legible images, intentionally a different scope from mock support |
| `tests/test_safety_independent.py`, `tests/test_mock_safety.py` | 20 original and 22 new independent executable adversarial cases |

Image annotations were manually checked against rendered pixels; the curation record is in the dataset files and contact sheets. The images and crops are fictional. Mock transcripts are explicit canned annotations, not recognition results. Exact byte hashing prevents filename-based transcript guessing. Unknown or modified bytes do not acquire a transcript.

The difference between 18 future-legible targets and 15 supported mock replays is intentional: a legible input may have no canned transcript. Evaluation must not treat mock replay completeness as OCR/VLM accuracy. Current image metrics are replay, quality-routing, abstention and downstream comparison contracts in `evaluation/results/offline-vision-contract.json`.

## External resources: reference versus adopted data

RxNorm/RxNav supplies optional live terminology, not clinical ground truth. Existing source evidence: [RxNav terms](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html) and [RxNorm licensing FAQ](https://www.nlm.nih.gov/research/umls/rxnorm/faq.html). The full RxNorm release is not bundled. The four-query live smoke artifact records historical connectivity/gating; the offline deliverable does not require it.

DailyMed and AHRQ MATCH were design/reference sources, not copied image corpora. ePillID, retired RxImage/Pillbox and MIMIC were considered only; none was downloaded or adopted. Dataset/source licensing and any required credentialing must be resolved separately before future use. No third-party license or clinical data agreement was accepted for the user. Original reference inventory remains in `docs/RESEARCH.md`.

NLM attribution:

> This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product.

## Release boundary

Release project-authored fictional fixtures and recorded engineering results. Exclude `.env`, credentials, patient documents, virtual environments and caches. A local key exists but is unused for inference; model absence is a deliberate scope decision, not a requirement to purchase access. No project redistribution license has been selected by the owner.

The application processes request-scoped uploads without a patient database. That does not establish HIPAA/GDPR compliance, regulatory approval or completed production privacy/security assurance. Keep development regression results separate from future held-out clinical/image evaluations.
