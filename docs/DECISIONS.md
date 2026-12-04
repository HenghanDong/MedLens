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


## ADR 010 — Canonical long-term runtime (2026-12-01)

Continue on the Python API and matching local frontend. Freeze the October Worker as a historical demo; disable current-frontend synchronization into its narrower API. This avoids implementing every new safety rule twice. Legacy 34-case parity remains a regression check of the old contract only.

## ADR 011 — Independent OCR and evidence integrity (2026-12-01)

Use optional local Tesseract English OCR behind MedicationExtractor. Mock stays the default. OCR retains literal transcript lines and normalized image boxes with incomplete coverage. Image extraction returns an ephemeral per-process HMAC receipt covering source identity, evidence and original observations. Modified or stale image claims abstain. The optional unbenchmarked model adapter is review-only even with independent OCR anchors: occurrence alone cannot validate cross-medication association. Keys are never required for local work.

## ADR 012 — Explicit administration semantics (2026-12-01)

Keep product strength, administered unit/volume, duration and complex regimen separate. Compare supported tablet/capsule/mL/unit counts using exact decimals and simple day/week durations. Do not derive a dose from strength or choose clinical intent. Concentrations are displayed with denominators and still require review; conditional/taper/PRN instructions abstain even if text agrees. Missing fields are not inferred.

## ADR 013 — Bounded, transient document processing (2026-12-01)

Local OCR uses stdin/stdout with deadline/output/concurrency limits; PDF text extraction runs in a disposable subprocess with wall-clock deadline and Linux CPU/memory limits. Reject unsupported image formats and binary-as-text. Limit request sizes, concurrent work and per-client request counts, reject cross-origin writes, suppress input in validation errors and remove remote fonts. These implementation controls do not replace deployment-specific access controls or independent security/clinical review.

## 2026-12-03 — Recover imperfect extraction without disguising human work

Keep spatial associations conservative and unconfirmed; retain ambiguous alternatives for review instead of guessing. Add crop/rotation/segmentation controls to reread pixels with the existing extractor interface. Preserve original uploads and prior source versions during the browser session.

Human correction is a separate signed ledger with a self-reported reviewer label and reason. It is neither authenticated identity nor OCR validation; comparison findings expose that basis and null confidence. This supports useful manual recovery while keeping machine recognition evaluation honest. No durable clinical audit record or participant study is claimed.

Use an optional deployment-wide signing key for workers, retaining ephemeral defaults for local development. Canonicalize integer-valued JSON floats so browser serialization does not invalidate unchanged evidence. Changed fractional coordinates and history still fail integrity checks.
