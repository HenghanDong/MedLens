# MedLens demo and video script

Use only fictional medication records. A product demonstration is not a patient-care workflow. Rehearse against the built application; record the version and replace any unavailable capability with an explicit limitation.

## Three-minute narrative

**0:00–0:20 — Problem.** “A medication bottle and a discharge list can describe the same medicine differently. Before someone can resolve the discrepancy, they need to see what each source actually says.” Show the comparison page.

**0:20–0:55 — Capture and review.** Load the fictional example sources. Show source labels, original text and available dates. “MedLens keeps the source evidence and asks us to review extracted fields.” Open the review step and confirm only the fields visibly supported. State whether this run uses text parsing, a real image model or pre-authored demo observations.

**0:55–1:35 — Compare.** Use a case where a bottle says metformin 500 mg once daily and a fictional discharge list says metformin 500 mg twice daily. “The strength agrees. Frequency differs between these sources. MedLens cannot decide which instruction is currently intended.” Show atorvastatin as the supported match and the unclear label as an uncertain item. In this demo the unresolved name prevents confidently asserting a source-only medication. Explain that source absence does not mean the person stopped taking it.

**1:35–2:05 — Evidence.** Open the discrepancy and reveal each original source excerpt. Point out the field that differs. “The comparison is deterministic after reviewed extraction and identity normalization. The model does not choose the prescription.” State whether terminology is live RxNorm or the explicitly labeled offline demo vocabulary.

**2:05–2:30 — Abstention.** Show a low-confidence/unreadable or incomplete record. “When evidence is missing, it asks for review.” Show BID versus every 12 hours if supported by the demo: these timing phrases are not automatically equated. If image credentials are unavailable, show the clear unavailable status rather than pretending to run vision.

**2:30–3:00 — Evaluation and close.** Open the actual evaluation report and state its sample type and denominator. “These are synthetic engineering tests, not clinical validation. Image extraction and direct-model baseline results are reported only if actually run.” Close on: “MedLens helps people prepare an evidence-backed conversation with a pharmacist or clinician.”

## Rehearsal checklist

- Start frontend and backend using README instructions; verify health and frontend routes.
- Load only the committed fictional example. Rehearse reset/reload so the demo is repeatable.
- Check the mode badge and explain offline versus live terminology accurately.
- Confirm frequency disagreement, unit-equivalent match, unknown/uncertain field and original evidence views.
- Verify narrow/mobile layout, keyboard review flow and error state.
- Check every spoken metric against evaluation/results and docs/EVALUATION.md.
- If presenting images, verify extraction genuinely runs on the displayed image with configured credentials.
- Do not show secrets, real patient labels, fabricated screenshots or a claimed public URL that has not passed smoke testing.

## Screenshot and deck plan

Capture the built UI: (1) source input, (2) field review with provenance, (3) frequency disagreement with both excerpts, (4) uncertain item and request for review. Name screenshots consistently under docs/screenshots when captured; these are requested shots, not a claim that files exist.

Five-slide outline: problem/source disagreement; product/evidence walkthrough; architecture/extraction → normalization → deterministic comparison → verification; measured synthetic results and unmeasured capabilities; limitations and next steps. A diagram can follow docs/ARCHITECTURE.md once finalized.

## Demo recovery

If live terminology is unavailable, switch visibly to the supported offline demo mode and state the limitation. If model credentials are unavailable, demonstrate text and confirmed structured evidence. If public hosting is unavailable, use the local reproducible demo and disclose that hosting is pending. Never invent a successful network/model/deployment run.

## Delivered rehearsal assets

Live demo: [MedLens](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site). Six actual desktop/mobile captures are in `docs/screenshots/`. The public demo reads text and UTF-8 text files; photos/PDFs display an explicit manual-transcription limitation. Do not narrate a successful photo upload as OCR. A narrated video has not been recorded.
