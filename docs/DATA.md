# Data inventory and permitted-use strategy

Reviewed 2026-10-14. The public demo must use fictional records only. No restricted clinical dataset has been downloaded or incorporated. External availability is not permission to redistribute.

| Resource | Source / rights evidence | Intended purpose | Decision and limitations |
|---|---|---|---|
| RxNorm API | [RxNav terms](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html): non-proprietary RxNorm content; no license needed for this API | Live identity lookup | Use with attribution and bounded requests; not clinical ground truth |
| Full RxNorm release | [NLM FAQ licensing section](https://www.nlm.nih.gov/research/umls/rxnorm/faq.html): UMLS agreement/account required; proprietary sources may need more licenses | Possible future local terminology | Not bundled; do not accept license on user's behalf |
| DailyMed labeling | [Official overview](https://dailymed.nlm.nih.gov/dailymed/about-dailymed.cfm) | Manually consult ingredient/strength/form examples | Referenced, not copied as an image corpus; per-item reuse rights not established here |
| ePillID | [Repository](https://github.com/usuyama/ePillID-benchmark), [MIT LICENSE](https://github.com/usuyama/ePillID-benchmark/blob/master/LICENSE), [README](https://github.com/usuyama/ePillID-benchmark/blob/master/README.md) | Future pill-recognition experiments | Repository license is MIT, while README calls dataset/software research-only and derives imagery from NLM sources. Resolve scope and source asset rights before reuse. Not downloaded or used in public demo |
| Retired RxImage / Pillbox | [NLM retirement notice](https://www.nlm.nih.gov/pubs/techbull/so21/so21_rximage_api.html) | Possible future image research | Retired API; archive reuse rights and availability require separate checking; not used |
| MIMIC-IV | [PhysioNet credentialed DUA](https://www.physionet.org/content/mimiciv/view-dua/3.0/), [access FAQ](https://physionet.org/about/faqs/) | Future clinical-text evaluation | Credentialing, training and DUA restrictions; no access accepted or attempted. Not a public demo dataset |
| AHRQ MATCH | [Toolkit rights notice](https://www.ahrq.gov/patient-safety/settings/hospital/match/index.html) | Workflow design reference | Public domain except marked copyrighted material. Referenced; not a medication observation benchmark |
| Project synthetic fixtures | Locally authored structured medication records and fictional documents | Unit tests, adversarial tests and reproducible demonstration | Project-authored; no patient data. No redistribution license has been selected. Label as synthetic. Count and measured results belong in docs/EVALUATION.md |
| User-created test photographs | Permission from creator needed | Image quality and extraction tests | Use only fictional printed labels; no third-party brand artwork or identifying patient labels needed |

## API attribution and operations

NLM requests this statement for applications using its data:

> This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product.

Use no NLM logo. Public RxNav access is free, with a limit of 20 requests/second/IP; NLM recommends a 12–24 hour cache. Implement lower practical limits. Terms are reviewed separately from any hypothetical paid or credentialed service. [RxNav terms](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html).

## Synthetic fixture protocol

Write expected outcomes independently from implementation, with source IDs, raw evidence, confirmation state and expected finding types. Include matched pairs, strength/frequency discrepancies, source omissions, duplicates, spelling noise, brand/generic variants, unit conversion, timing ambiguity, missing fields, form/route distinctions, poor image quality and document prompt injection. Preserve negative cases where comparison must abstain.

Represent strength separately from the instruction dose. Mark unknown source dates explicitly. Render fictional label/document images for camera tests and vary blur, crop, glare, rotation and resolution. Generated imagery is not clinical imagery; structured fixture tests do not measure OCR/VLM accuracy.

Keep development examples and held-out evaluation cases distinct. Document authorship, deterministic seeds when used, revision history and the definition of each expected label. Freeze the benchmark before scoring a revision. Disclose if cases were added after a failure; regression coverage and held-out generalization are different claims.

## Privacy and release boundary

No PHI is required for the hackathon. Do not upload real patient documents to third-party models or public hosting. The prototype's intended request-scoped processing must be verified by integration tests and deployment inspection; this document does not assert HIPAA/GDPR compliance. Release only project-authored fictional fixtures. A dataset candidate is not an adopted dataset.

## Adopted artifacts

- `datasets/synthetic/reconciliation_cases.json`: 34 independent specification-derived cases.
- `evaluation/red_team_cases/cases.json`: 20 adversarial fixtures from that set, plus 20 independently authored executable safety tests.
- `datasets/synthetic/extraction_cases.json`: 12 manually specified transcription parsing cases.
- `datasets/synthetic/images/`: three project-rendered fictional label images (clear, blurred, low resolution), used only for quality gates and abstention. No model accuracy claim.

These are development/regression fixtures, not a held-out generalization benchmark. No ePillID, MIMIC or other externally sourced patient/image corpus was adopted.
