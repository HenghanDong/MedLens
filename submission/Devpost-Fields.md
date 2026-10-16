# Prepared Devpost entry text

Prepared for DSH Hacks V2 on 2026-10-16. These are truthful copy-ready values, not a claim that the authenticated form has these exact controls or limits. No submission receipt exists yet. Public requirements and conflicts: `docs/COMPETITION.md`.

## Project name

MedLens

## Tagline

See where medication sources disagree.

## Inspiration / problem

Medication information can be fragmented across discharge lists, bottle labels and transcribed instructions. MedLens helps inspect differences between those sources while preserving the evidence. It prepares information for human review; it does not decide a treatment plan. The workflow is informed by the AHRQ MATCH toolkit: https://www.ahrq.gov/patient-safety/settings/hospital/match/index.html.

## What it does

Users add sources, review structured medication observations, confirm what the evidence says and compare sources. Results show agreements, strength and frequency differences, source-only records, possible duplicates and uncertainty. Original images/text and normalization methods remain available for inspection. A discrepancy never establishes which prescription is correct.

## How we built it

The application separates a MedicationExtractor provider interface from normalization, deterministic reconciliation and evidence verification. The default provider is offline mock replay for exact known synthetic image files, with explicit labels and rejection of unknown images. Text parsing, user review, comparison and reporting work without paid inference. A future model adapter is optional behind explicit configuration; no live model extraction is represented in the demo. RxNorm provides optional live terminology; a clearly labeled limited vocabulary supports fully offline demonstrations. The canonical API uses Python, FastAPI and Pydantic. A dependency-free Worker serves the deployed demo, and the interface uses HTML/CSS/JavaScript. Codex assisted development, testing, research and documentation.

## Challenges

Missing or unreadable evidence cannot establish that a medication is absent. A user correction cannot borrow a substring of another strength. An interval schedule such as every12hours cannot be presumed equivalent to a twice-daily count. We also had to keep mock annotations visibly distinct from model predictions and preserve provenance when pasted text overrides an uploaded image.

## Accomplishments

The independently tested core covers34 synthetic reconciliation cases and exact hosted/Python parity on those cases. The24-image synthetic corpus exercises exact fixture replay, quality and uncertainty; three unknown/re-encoded image cases abstain, and12 image-pair workflows pass their expected deterministic findings.102 Python tests and47 JavaScript tests pass, including42 independently authored safety tests across two phases. These are synthetic software/replay results, not clinical or image-model accuracy. Desktop/mobile workflows have been checked against real local APIs, with public deployment smoke verification recorded separately.

## What we learned

Recognizing a medication name is only one part of reconciliation. Structured provenance, conservative equivalence rules, confirmation and explicit abstention are necessary for making a source comparison inspectable. An image fixture replay is useful for reproducibility but cannot estimate the accuracy of a real vision model.

## What's next

Evaluate the separate vision layer against manually curated permitted imagery, freeze a comparable baseline, and have pharmacists review wording and workflow. Improve complex-product and instruction handling before expanding into real clinical use. No clinical validation, users, time savings or health outcomes are claimed.

## Built with

Python3.12; FastAPI; Pydantic; httpx; Pillow; pypdf; RxNorm/RxNav; JavaScript; HTML; CSS; stateless Worker deployment. OpenAI is an optional future extractor adapter, not an executed inference dependency in this phase.

## Links

- Working demo: https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site
- Full source: entire-project ZIP, prepared for upload. A public GitHub repository has not been created.
- Code PDF: `MedLens-Code-Appendix.pdf` prints authored source; generated embedded byte payloads and exact full files remain in the ZIP.
- Project description: `MedLens-Project-Description.pdf`, one page.
- Demo video: `MedLens-Demo.mp4`, actual application footage with visible English captions; no narration or live OCR is represented.
- Optional pitch: `MedLens-Pitch.pptx`, six editable slides; not a confirmed separate public requirement.
- Executive summary: `MedLens-Executive-Summary.md`.
- Screenshots: `docs/screenshots/07-offline-fixture-gallery.png`, `08-offline-fixture-review.png`, `09-offline-fixture-results.png`, `10-offline-mobile-results.png`, `11-offline-unknown-image.png`.

## Authenticated fields still unobserved

Video URL versus direct-file upload, size/duration limits, repository versus code-PDF interpretation, team/account identities, and legal/eligibility declarations are not visible before login/join. Do not invent or attest them. The owner must perform any required personal account, identity, eligibility or legal step. After legitimate access is available, ordinary fields and files can be populated from this package.
