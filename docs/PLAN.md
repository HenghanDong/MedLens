> Historical competition snapshot. Current long-term implementation and exact limits: [2026-12-01 report](LONGTERM_REPORT.zh-CN.md).

# MedLens delivery plan

Scope: synthetic-first medication-source reconciliation, never treatment selection. Owner: project lead. Research, backend, frontend proceed independently with explicit file ownership. Independent testing and safety roles run after builders finish, and findings become regression cases.

## Milestones / acceptance

1. Research/specification: authoritative source notes, dataset license inventory, structured model, safety policy.
2. Deterministic core: conservative strength/frequency equivalence, partial and ambiguous inputs, evidence verification. Offline tests.
3. RxNorm: live HTTP adapter, mocked offline tests, candidates never silently accepted.
4. Ingestion: source text and photos; image quality gates; optional credential-backed VLM; confirmation.
5. UX: upload → evidence review → confirmation → comparison → original evidence. Mobile and keyboard checks.
6. Evaluation: independently specified synthetic fixtures; confusion counts and abstention; extraction metrics only where actually measured; baseline unavailable unless actually run.
7. Red team: malformed input, missing evidence, duplicates, route/form, injections, unclear names, temporal ambiguity. Fix serious findings.
8. Deployment: reproducible Python container; hosted worker adapter if available, with parity tests before publication. Public demo uses only synthetic evidence.
9. Package: README, demo script, honest submission description, status and minimum human-only actions.

## Agent ownership

- Lead/architect/integration: root, docs/PLAN, SPEC, ARCHITECTURE, DECISIONS, README, packaging.
- Healthcare/data/demo: research agent, RESEARCH, DATA, SAFETY, DEMO, SUBMISSION.
- Backend/AI: backend agent, backend/ and requirements.
- Frontend/design: frontend agent, frontend/.
- Independent testing/evaluation and safety/red team: new assignments after build; independent fixtures authored by lead before reading implementation.

## Completion tracking

See docs/STATUS.md for verified outcomes and unresolved external requirements. Do not count configured extraction as evaluated extraction or source synchronization as a submitted hackathon entry.
