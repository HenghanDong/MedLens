# MedLens

**See where medication sources disagree.**

MedLens preserves medication-source evidence, asks people to review extracted fields, and compares those records deterministically. It shows disagreements and uncertainty without choosing a prescription or recommending treatment changes. **Research prototype; not clinically validated. Use fictional data.**

[Public demo](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site) · [Current delivery status](docs/STATUS.md) · [Competition requirements](docs/COMPETITION.md)

The updated offline-image release is publicly deployed and passed current API/browser verification. It includes a gallery of24 synthetic image fixtures. Known exact image bytes replay clearly labeled annotations; arbitrary images receive no invented medication details. This is mock fixture replay, not OCR or image-model recognition.

![Offline evidence review](docs/screenshots/08-offline-fixture-review.png)

## Run offline

Requires Python 3.12+:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
cp .env.example .env
EXTRACTOR_PROVIDER=mock MEDLENS_ALLOW_PAID_INFERENCE=false ./scripts/run-local.sh
```

Open `http://127.0.0.1:8000`. The launcher prefers an existing ignored `.runtime312` environment; set `MEDLENS_PYTHON=.venv/bin/python` to choose your environment. API documentation is at `/docs`. `PORT` changes the port.

**No model key or paid inference is needed.** A locally present API key has not been used for this phase and never enables inference by itself. The provider defaults to `EXTRACTOR_PROVIDER=mock`. The future OpenAI adapter requires both `EXTRACTOR_PROVIDER=openai` and `MEDLENS_ALLOW_PAID_INFERENCE=true`, plus server-side credentials. Keep both settings at their offline defaults for this deliverable. Credentials remain outside source control and browser assets.

Try a gallery discharge list and bottle image. The application uploads actual fixture bytes, identifies an exact SHA-256 match, and labels every replay. Review the original image, confirm observations, compare, and expand the evidence. Uploading an unknown image returns no extracted observations. An unreadable or incomplete source cannot establish that a medication is absent.

Text extraction works independently of the image provider. Paste one row per medication:

```text
Metformin | 500 mg | twice daily | tablet | oral
Atorvastatin | 20 mg | daily | tablet | oral
```

UTF-8 text files are supported. The Python service also reads text-layer PDFs; scanned PDFs need manual transcription. Missing or `?` fields remain unknown. Editing an observation preserves its original evidence and resets confirmation; unsupported edits remain uncertain.

## Architecture and runtime scope

Source evidence → quality checks → provider interface → structured observations → human confirmation → terminology → deterministic comparison → evidence verification.

`MedicationExtractor` separates offline fixture replay from a future explicitly enabled model adapter. Python runs actual Pillow quality heuristics before image extraction. The hosted Worker replays known fixture quality annotations and discloses that difference; it performs no general image-quality analysis or PDF parsing. Both runtimes retain raw fields, evidence, dates, provenance, confirmation, and incomplete-source coverage. Approximate RxNorm candidates stay unresolved. BID and q12h are not assumed equivalent.

The frontend is buildless HTML/CSS/JavaScript. FastAPI/Pydantic is canonical; the dependency-free hosted adapter is checked against it. No patient database, clinical integration, or treatment engine is included.

## Verified engineering results

| Check | Result |
|---|---|
| Python tests | 102 passed, including 20 original and 22 new independently authored safety tests |
| Hosted JavaScript tests | 47 passed |
| Reconciliation | 34/34 synthetic expected-label cases; TP14, FP0, FN0, TN156 across five discrepancy labels |
| Cross-runtime parity | 34/34 exact type sets, counts, and input rejection |
| Offline image contract | 24 fixtures: 15 replay, 9 abstain; 24 quality expectations; 3 unknown-image abstentions; 12/12 comparison pairs |
| Text and terminology | 12 text cases exact; 58/60 fields populated as expected; 14 resolved demo names and 4 abstentions |
| Browser QA | Seven check groups passed on both local Python and hosted runtimes |

These are small synthetic engineering/replay checks, **not image recognition accuracy, clinical performance, or held-out generalization**. Future vision annotations identify 18 legible images, intentionally distinct from the mock provider's 15 supported replays. No paid model or direct-LLM baseline ran. [Evaluation details](docs/EVALUATION.md) link actual artifacts and denominators.

## Reproduce checks and hosting

```sh
.venv/bin/python -m pytest backend/tests tests -q
.venv/bin/python -m evaluation.run
.venv/bin/python -m evaluation.extraction
.venv/bin/python -m evaluation.vision
node --test sites/medlens/worker/core.test.mjs
MEDLENS_PYTHON=.venv/bin/python node scripts/verify-hosted-parity.mjs
node scripts/build-hosted.mjs
bash sites/medlens/scripts/build.sh
node sites/medlens/scripts/validate-artifact.mjs
```

Browser checks use `scripts/browser-mock-qa.cjs`, with `MEDLENS_URL`, `MEDLENS_RUNTIME`, `PLAYWRIGHT_MODULE` and `CHROME_PATH` as needed. Fixture download/replay and comparison run offline; optional live RxNorm is a separate network dependency. The existing four-query RxNorm smoke artifact is historical connectivity evidence, not an offline requirement.

The Site subtree builds independently from its tracked embedded assets. [Hosted notes](sites/medlens/README.md) describe its scope. Publish only after syncing the final frontend and datasets, using the existing Site identity.

A non-root Python Dockerfile is prepared. Its image build has not been verified because the Docker daemon was unavailable. Keep the runtime offline explicitly:

```sh
docker build -t medlens .
docker run --rm -p 8000:8000 -e EXTRACTOR_PROVIDER=mock -e MEDLENS_ALLOW_PAID_INFERENCE=false medlens
```

## Competition handoff

DSH Hacks V2 closes **November 14, 2026, 23:45 PST / November 15, 15:45 Asia/Shanghai**. The official requirement inventory and conflicting older dates are preserved in [COMPETITION.md](docs/COMPETITION.md).

`submission/` contains a one-page PDF, six-slide deck, executive summary, code appendix PDF, and an approximately 82-second actual application demo MP4 with captions. The finalized project ZIP includes all source, fixtures, evaluation evidence, video and submission assets; see [SUBMISSION.md](docs/SUBMISSION.md). A deck is optional according to the public requirements inspected; GitHub versus code-PDF wording still needs the authenticated form.

**No entry has been submitted.** The legitimate Devpost UI requires account login/join. The human action is to sign in, join the event, and personally review eligibility and any terms/declarations. No key purchase or model setup is required. No eligibility or legal attestation has been made on the user's behalf.

[Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/DECISIONS.md) · [Data](docs/DATA.md) · [Safety](docs/SAFETY.md) · [Red team](docs/RED_TEAM.md) · [Demo](docs/DEMO.md) · [Completion](docs/COMPLETION.md)

This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product.
