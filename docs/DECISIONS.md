# Decisions

Updated 2026-10-16. Earlier decisions below are retained with their present scope; no historical lack-of-credentials statement is a current blocker.

## ADR 001 — Deterministic comparison (2026-10-14)

Separate source interpretation from deterministic reconciliation. Raw observations, evidence and normalization remain distinct. A direct-LLM comparison was considered but not selected. Confirmation, evidence verification and abstention are explicit states; the system cannot choose a prescription.

## ADR 002 — Small stateless stack (2026-10-14)

Python 3.12/FastAPI/Pydantic and a buildless HTML/CSS/JavaScript interface minimize dependencies. No patient database or durable clinical workflow is included. The hosted Worker remains an adapter verified against the canonical Python comparison core.

## ADR 003 — Conservative identity and timing (2026-10-14)

Exact/normalized RxNorm identities or a limited labeled demo vocabulary are accepted; approximate matches remain candidates. BID and q12h retain different semantics. Confidence thresholds are engineering gates, not calibrated clinical probabilities.

## ADR 004 — Provider isolation and offline default (updated 2026-10-16)

The current user instruction explicitly excludes paid OpenAI inference. A local key exists but was not used. `MedicationExtractor` defaults to `EXTRACTOR_PROVIDER=mock`; a future OpenAI adapter requires both explicit provider selection and `MEDLENS_ALLOW_PAID_INFERENCE=true`. A key alone never enables calls, and the frontend rejects file uploads unless health verifies mock mode. No purchase/configuration request is needed for completion.

The mock adapter accepts only exact approved synthetic-image SHA-256 values and labels annotation replay. Unknown images abstain. This replaces the earlier optional-model-centric demo plan without inventing OCR.

## ADR 005 — Runtime transparency (updated 2026-10-16)

Keep the canonical Python quality gate and PDF parser. The Worker embeds 24 approved fixtures and replays their known quality annotations; it does not claim a general image-quality algorithm, OCR or PDF support. The independent Site subtree retains its existing identity and requires no paid provider. Updated publication must be verified separately from the earlier public text release.

## ADR 006 — Evidence regressions (2026-10-14 onward)

Require complete-token field evidence, instruction support and field/observation confidence. Preserve concentration denominators and original evidence through edits. Independent tests demonstrated why substring-only checks and unsupported corrections could create false reassurance. Regression tests now require uncertainty.

## ADR 007 — Incomplete coverage and mixed-input provenance (2026-10-16)

Unreadable, unknown, cropped or empty image sources carry incomplete coverage and suppress medication-absence claims. A reviewed known fixture can represent its complete annotated record; this does not establish real-world source completeness or current intent. Supplied text overriding an image is labeled as supplied text, with the uploaded fixture ID retained only as context.

## ADR 008 — Separate gold definitions (2026-10-16)

Use the mock manifest/contract gold to test replay and downstream behavior. Preserve 18 future-legible image targets separately from the mock's 15 supported replays. Report 24 image contracts, unknown-image abstention and comparison pairs as software checks; no image-recognition or direct-LLM baseline score exists.

## ADR 009 — Packaging and competition handoff (2026-10-16)

Prepare working software, a demo video, a one-page PDF, code PDF and project ZIP for confirmed DSH Hacks V2 requirements. A six-slide deck and executive summary are optional supporting material. Preserve official schedule conflicts and authenticated-form ambiguities in `docs/COMPETITION.md`. No entry, eligibility declaration or legal attestation can be claimed before the legitimate account flow succeeds.

Use pinned dependencies, bounded streamed bodies, no patient persistence and non-root container packaging. Docker build verification remains unavailable without a daemon. These choices are not completed production or clinical certification.
