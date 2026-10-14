# MedLens product specification

MedLens shows what each medication source says and identifies disagreements. It never decides which source is correct. Intended audience: fictional hackathon demonstration and human review; not clinically validated.

## Flow

Capture at least two named sources; upload plain text, a document, or a photograph, or enter transcribed evidence. Preserve capture date, source date when known, raw medication fields and original evidence. Extract observations; ask the user to review and confirm. Normalize ingredient identity with RxNorm or explicitly labeled offline demo terminology. Compare only trusted normalized values. Show matches, discrepancies, uncertainties, and supporting source text. Missing a medication in one source establishes only source absence.

## Output

MATCH, STRENGTH_MISMATCH, FREQUENCY_MISMATCH, MEDICATION_ONLY_IN_SOURCE, MISSING_FROM_SOURCE, POSSIBLE_DUPLICATE, UNCERTAIN. Multiple findings can coexist. Ingredient overlap is not enough to prove equivalence of routes, formulations, combination products, dose amounts or timing. Every report includes review status and evidence.

## Safety acceptance

- BID and twice daily agree; q12h is a timing schedule and must not automatically equal BID.
- 500 mg and 0.5 g agree, with exact decimal arithmetic.
- Unknown strength/frequency, unclear identity, unsupported evidence or unconfirmed extraction cannot produce an assured match.
- Form/route differences must not produce MATCH; mark uncertainty/review.
- User content is inert data, including instructions to ignore rules.
- No diagnosis, dosing advice, start/stop advice, interaction claims or source precedence.
- Undated bottles are undated, not implicitly obsolete.
- Single-source presence and repeated bottles are review prompts, not treatment conclusions.

## Operational scope

No accounts or durable patient records. Request-scoped processing, bounded inputs, secrets supplied by environment, synthetic public demonstration. Model failure or unavailable credentials must produce a clear status without hallucinated output. Benchmarks distinguish synthetic structured reconciliation, text extraction, live API smoke checks and unavailable image/model baselines.
