> Historical competition material (October 2026). This document is retained for provenance; it is not the current product roadmap, release status or submission task. See the root README for the long-term project.

# Offline demo and video

Updated 2026-10-16. Use only fictional medication evidence. The current video is `submission/MedLens-Demo.mp4`, approximately 82 seconds of actual local application interaction. Captions, original recording and provenance are in `submission/demo/`; this is not a credential-backed vision demonstration.

## Repeatable walkthrough

1. Start the Python application with `EXTRACTOR_PROVIDER=mock MEDLENS_ALLOW_PAID_INFERENCE=false`. Verify health and the visible offline banner. Explain: “Known synthetic fixtures replay annotations; this is not OCR.”
2. Select the gallery discharge list and metformin bottle. The browser downloads and uploads the actual image bytes; exact hashes identify the fixture. Show the original image and replay provenance.
3. Review extracted fields and confirm them against visible evidence. Edit a field briefly to show confirmation resets and the original source remains available. Restore only what the source supports.
4. Compare. Show the metformin frequency difference and evidence from both sources. State that MedLens cannot determine which instruction is currently intended. Show the supported atorvastatin match if present.
5. Upload an unknown image or use an unreadable fixture. Show zero invented observations and a review/retake state. Incomplete coverage suppresses medication-absence claims.
6. Close with the measured software/replay results and the limit: synthetic contract tests do not establish image recognition or clinical accuracy.

Suggested closing: “MedLens makes source disagreements easier to inspect and discuss with a pharmacist or clinician. It does not choose treatment.”

## Actual evidence

`docs/screenshots/07`–`11` capture the current Python gallery, review, report, mobile layout and unknown-image state. `hosted-07`–`11` capture the local hosted adapter. Both `mock-qa-results.json` and `hosted-mock-qa-results.json` report seven passing check groups. Browser QA also verifies uploads are blocked when capabilities do not confirm the mock provider.

The updated offline-image release is public and passed fresh API/browser checks on2026-10-16. Current hosted screenshots and QA JSON identify the actual publicURL.

## Presentation and recovery

The prepared deck has six slides; it is optional according to the inspected public competition requirements. The one-page description PDF and demo video are required materials, with actual form limits still login-gated; see `docs/COMPETITION.md`.

Use offline demo terminology for a network-independent walkthrough. Unknown inputs should remain unknown. If hosting or a fixture fails, show the local application and state the limitation. Do not enable paid inference, expose credentials, invent a successful model run, or narrate mock replay as visual understanding.
