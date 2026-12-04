> Historical competition snapshot. Current long-term implementation and exact limits: [2026-12-04 v0.3 report](V03_REPORT.zh-CN.md). The remainder of this page is historical and does not describe the current Python service.

# Project status

Updated 2026-10-16.

The offline-image release is implemented and verified locally on Python and the hosted adapter. It includes a 24-image synthetic gallery, actual byte uploads, exact-hash mock replay, evidence/crop provenance, editable observations, confirmation, deterministic comparison, uncertainty and reports. Unknown images abstain. Incomplete sources cannot establish medication absence.

`EXTRACTOR_PROVIDER=mock` is the default. A present local key was not read for this work or used for inference. Paid model use additionally requires explicit provider selection and `MEDLENS_ALLOW_PAID_INFERENCE=true`; it remains disabled. The frontend blocks file uploads if health does not verify a mock provider.

102 Python tests, 47 Node tests, 34 exact parity cases, 24 image contracts and 12 image-comparison pairs pass. Both current local browser suites pass seven check groups. See `docs/EVALUATION.md` for artifact links and limits. Mock replay is not OCR, vision accuracy or clinical validation.

The [public offline-image demo](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site) was updated successfully on2026-10-16. Public API smoke and all seven browser check groups passed, including real fixture downloads/uploads and unknown-image abstention. Docker packaging is prepared but daemon-based build verification remains unavailable.

DSH Hacks V2 is confirmed. Deadline: November 14, 2026, 23:45 PST / November 15, 15:45 Asia/Shanghai. Official requirements, older date conflicts and form-access limits are in `docs/COMPETITION.md`. Submission materials are prepared under `submission/`; the refreshed code PDF and final ZIP are tracked in `docs/SUBMISSION.md`.

No entry has been submitted. The legitimate Devpost UI is blocked at login/join. The remaining human action is to sign in/join and review eligibility and any terms/declarations personally. No key purchase or inference setup is required; no attestations were accepted for the user.

## Five remaining risks

1. Synthetic development fixtures do not establish clinical generalization, user benefit, or reliability on patient records.
2. Mock image replay has no general reading ability; future model/OCR performance and baselines remain unmeasured.
3. Terminology and instruction coverage are limited; confidence gates are engineering thresholds, and optional RxNorm introduces network latency/outages.
4. Incomplete, stale or corrected evidence cannot establish current intended treatment; confirmation does not replace professional review.
5. Production security, privacy, load and comprehensive accessibility have not been validated; public-demo data must remain fictional.
