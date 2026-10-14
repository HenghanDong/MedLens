# MedLens delivery report

2026-10-14. The working public prototype is deployed: [MedLens](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site).

## Product and architecture

Built source capture, text/file ingestion, editable observation review with confirmation, deterministic reconciliation, uncertainty, evidence inspection, responsive desktop/mobile UI and printable reports. Python provides text-layer PDF parsing, image quality checks and optional strict-schema vision integration; the public Worker explicitly supports text only. RxNorm supports exact/normalized identity and approximate candidates without silently accepting spelling guesses. Synthetic demonstration and offline tests need no key.

Perception → structured observations → human review → terminology → deterministic comparison → evidence verification → constrained explanation. Raw evidence remains separate from normalization and edits. No treatment decision, source precedence or medication changes are generated.

## Evidence

- 66 Python tests pass, including 20 independently authored safety tests; two upstream deprecation warnings.
- 43 hosted JavaScript tests pass; artifact builds and validates as Worker ESM.
- 34 synthetic expected-label cases pass. Across five discrepancy labels: TP 14, FP 0, FN 0, TN 156; precision/recall/F1 1.00 on these development fixtures.
- 34/34 exact cross-runtime cases pass (type sets, counts, input rejection).
- 12 synthetic transcription cases have exact raw fields; 58/60 slots are populated, matching the intentionally missing values.
- 18 offline terminology examples: 14 resolvable correct identities and four deliberate abstentions. Four live RxNorm smoke queries: three known terms resolve, the misspelling remains a candidate.
- Three generated fictional label images exercise quality/abstention: clear image requests review without credentials; blurred and low-resolution images request retake. Vision schema handling is tested with mocked responses only.
- Local Python, local Worker and actual public demo pass desktop/mobile browser workflows. Public API health, extraction, comparison and malformed-input smoke checks pass. Six public screenshots and separate Python screenshots are preserved.

The benchmark is tiny, synthetic and development-oriented; it is not a held-out clinical/image study. Zero selected unsafe-phrase/missing-evidence detections are narrow sample checks, not a general unsafe-recommendation rate. No live image-model or direct-LLM baseline score exists.

## Safety review

Independent tests found five unsupported-match defects: discarded concentration denominator, numeric substring evidence, name substring evidence, omitted instruction verification and ignored field confidence. All five have passing regression coverage. Observation confidence gating, bounded request bodies, confirmation, retained correction provenance and static explanations add safeguards. Complex timing, route/form differences and unresolved identities remain review items.

## Deployment and submission

Public deployment succeeded using the verified hosted source commit `f2574ae684e06968c2c12cdc6254b390d75af017`. The code is synchronized to the Site source repository. The full project also has a local `main` Git snapshot; no public GitHub repository or PR was created.

Submission prose, research/data notes, architecture, decisions, safety policy, evaluation artifacts, demo script and actual screenshots are prepared. No competition portal, eligibility information or submission account was supplied; no entry was submitted or legal terms accepted. A narrated video remains to be recorded if the eventual competition requires one. No project redistribution license has been selected.

The Python container is prepared but its build could not run because the Docker daemon is unavailable. Local Python execution and public Worker deployment are verified separately.

## Five highest-priority remaining risks

1. No clinical validation or representative real-world benchmark; synthetic performance does not establish patient benefit or reliability.
2. Hosted images/PDFs abstain; local vision has no credential-backed evaluation or model baseline.
3. Limited terminology/instruction coverage, uncalibrated confidence and external RxNorm latency/outages.
4. Incomplete or outdated source evidence cannot establish current intent; correction confirmation cannot substitute for clinical review.
5. No production privacy, security, load or full accessibility certification; use only fictional data in the public demo.

Minimum external actions for a fuller submission: configure a server-side model key and evaluate real fictional label images; provide the intended competition portal/eligibility details; select repository visibility/license and record a video if required; personally complete any legal attestations. These do not prevent using the delivered text demo.
