# Decisions

## ADR 001 — Structured, deterministic comparison (2026-10-14)
Decision: probabilistic extraction is separate from deterministic reconciliation. Alternative: direct LLM comparison. Reason: explicit, testable equivalence and provenance. Consequence: confirmation and abstention are first-class states.

## ADR 002 — FastAPI and buildless frontend
Decision: Python 3.12/FastAPI/Pydantic, vanilla JavaScript/CSS. Alternatives: React, database, agent orchestration frameworks. Reason: small deployable scope with minimal moving parts. Consequence: stateless requests; no durable clinical workflow.

## ADR 003 — Conservative identity and timing
Decision: exact/normalized RxNorm matching, separate ambiguous candidates; curated fixture identities clearly labeled offline demo. Approximate matches do not autoaccept. BID and q12h retain different semantics. Alternative: fuzzy matching with broad daily-count normalization. Reason: false assurance can conceal disagreement. Consequence: higher abstention, explicit user review. Thresholds are engineering gates, not empirically calibrated probabilities.

## ADR 004 — Optional image model, honest evaluation
Decision: configurable vision extraction, no bundled key; offline text and structured synthetic cases always runnable. Alternative: fabricate OCR output for photos. Reason: unavailable credentials cannot justify invented evidence. Consequence: image extraction stays blocked until credentials exist and must be evaluated separately. Baseline results reported only if executed.

## ADR 005 — Stateless demo and deployment
Decision: retain FastAPI canonical implementation and reproducible container; use available Sites hosting only if adapter parity can be demonstrated. Alternatives: paid cloud/provider signup. Reason: no payment or account attestation authorized. Consequence: disclose hosting runtime differences and feature gaps; private hosting preserved unless public audience is explicitly supported and configured.

## ADR 006 — Evidence regressions and independent review
Decision: complete-token evidence matching, field-level confidence, instruction verification and concentration preservation are required before a supported finding. Alternatives: substring quotes and numerator-only strength. Reason: independent red team demonstrated unsupported matches. Consequence: corrections remain reviewable when original evidence does not substantiate the edited value. Observation confidence below .8 also prevents a supported finding; this engineering gate is not clinically calibrated.

## ADR 007 — Confirmed hosted scope
Decision: publish a dependency-free Worker adapter that abstains from photo/PDF extraction and supports text, UTF-8 text files and RxNorm. Alternative: postpone all deployment until Python hosting credentials are available. Reason: a verified, transparent demo is available through existing hosting. Consequence: visible capability disclosure, separate runtime documentation and 34-case exact comparison parity. Python's optional vision path remains separate and unmeasured with live models.

## ADR 008 — Packaging and privacy defaults
Decision: pin tested dependencies, disable automatic telemetry export, enforce streamed request limits, run the prepared container without root, and omit patient persistence. Alternative: implicit environment-dependent framework telemetry and content-length-only limits. Reason: simple reproducibility and explicit handling boundaries. Consequence: this still is not a completed clinical privacy/security assessment; Docker daemon absence prevents verifying the container itself. No redistribution license is chosen without owner decision.
