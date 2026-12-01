> Historical competition material (October 2026). This document is retained for provenance; it is not the current product roadmap, release status or submission task. See the root README for the long-term project.

# DSH Hacks V2 submission handoff

Updated 2026-10-16. Prepared materials are not a submission receipt. **No entry has been submitted; no eligibility/legal declarations have been accepted.**

The latest official deadline is **November 14, 2026, 23:45 PST / November 15, 15:45 Asia/Shanghai**. [COMPETITION.md](COMPETITION.md) preserves official links, conflicting older dates and retrieval evidence. The public overview requires working software, demo video, one-page project PDF and GitHub/code PDF; an official update additionally requires the entire-project ZIP. The GitHub/code-PDF alternative-versus-both wording and actual upload limits remain unresolved until the authenticated form is accessible. A deck is optional in the inspected public requirements.

## Paste-ready project prose

**Name:** MedLens

**Tagline:** See where medication sources disagree.

**Problem:** A discharge list, a bottle label and a transcribed record can disagree. People reviewing those sources need to inspect what each actually says before a pharmacist or clinician can resolve current intent.

**Solution:** MedLens preserves source evidence, extracts reviewed observations, normalizes identities conservatively and compares medication fields deterministically. It exposes disagreements, duplicates and uncertainty without choosing a prescription or recommending treatment changes.

**Implementation:** Python/FastAPI/Pydantic and a dependency-free JavaScript Worker adapter share a buildless HTML/CSS/JavaScript interface. The default `MedicationExtractor` is an offline mock: actual uploaded bytes must exactly match an approved synthetic fixture hash before annotations are replayed. Every replay is visibly labeled. Unknown images abstain. Text parsing works independently; future paid model use requires explicit double opt-in and is disabled for this deliverable.

**Evidence:** 102 Python tests, 47 Node tests and 34 exact cross-runtime cases pass. The 24-image contract includes 15 supported replays and nine abstentions, with three unknown-image abstentions and 12/12 comparison pairs. Both local runtime browser suites pass seven check groups. These are synthetic software/replay results, not OCR accuracy, clinical validation or demonstrated patient benefit. No paid inference or direct-LLM baseline was run.

**Design contribution:** Separate uncertain source interpretation from deterministic comparison; retain original quotes/images through correction; make confidence, incomplete coverage and abstention visible. A confirmed field still needs supporting evidence. An unreadable source cannot imply medication absence.

**Limitations:** No general image reading in mock mode; no clinical, privacy/regulatory, production-load or comprehensive accessibility validation; limited terminology/instruction coverage. MedLens helps prepare questions for a pharmacist or clinician and does not determine intended treatment.

## Prepared materials and remaining packaging

| Material | Current artifact/status |
|---|---|
| Interactive software | Updated public offline-image demo deployed; fresh API and seven-group browser smoke passed |
| Demo video | `submission/MedLens-Demo.mp4`: 82.308-second actual offline application walkthrough with burned English captions; captions and recording evidence in `submission/demo/` |
| One-page project PDF | `submission/MedLens-Project-Description.pdf` |
| Project code PDF | `submission/MedLens-Code-Appendix.pdf`; regenerated after final authored-source changes |
| Entire-project ZIP | `artifacts/medlens-submission.zip`, generated from committed source; secrets, environments, caches and private build files omitted |
| Optional deck | `submission/MedLens-Pitch.pptx`, six slides |
| Optional executive summary | `submission/MedLens-Executive-Summary.md` |
| Screenshots / QA | Actual local Python/hosted images and both mock QA artifacts in `docs/screenshots/` |
| GitHub | No public GitHub repository created; form interpretation remains unresolved |

## Human action and authenticated form

The legitimate native Devpost manage-submissions flow is blocked at login/join. The human must sign in, join the event, and personally review student/age eligibility, any geographic restrictions and terms/declarations. The project team has not attested to eligibility. Once access is available, verify exact fields, video host/length, upload limits, GitHub/code-PDF interpretation and final ZIP/code freshness before submitting. Preserve the confirmation receipt after an actual successful submission.

No model key or purchase is required for the offline submission. Do not replace honest mock labels with OCR claims. No user messages were sent to organizers.

## Attribution

This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product. Existing terms/data-source evidence is retained in `docs/DATA.md`.
