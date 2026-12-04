# MedLens

**Compare medication sources. Keep the evidence visible.**

MedLens turns source text and supported label images into medication observations, asks a person to review them, and compares the reviewed records using deterministic rules. It reports agreements, differences and uncertainty. It does not choose a prescription, recommend treatment changes, or establish what someone is actually taking.

**Research prototype. Not clinically validated. Use fictional data when trying the public or development demos.**

![Evidence review with a fictional medication label](docs/screenshots/v03-review-desktop.jpg)

[v0.3 中文功能报告](docs/V03_REPORT.zh-CN.md) · [v0.2 历史报告](docs/LONGTERM_REPORT.zh-CN.md) · [当前评估说明](docs/EVALUATION.md)

## What works

- Paste a medication list or upload a UTF-8 text file or supported PDF text layer.
- Run without a model account or API key. Default `mock` mode replays annotations only for the 24 known synthetic images, with explicit labels; it does not read arbitrary photos.
- Use the optional local OCR adapter to read English text in new supported images. The separately installed OCR engine runs locally. Its output is fallible and every extracted field requires review.
- Crop, rotate and reread selected image regions with selectable page layouts; inspect conservative cross-line proposals.
- Save human transcription separately from OCR, with source regions, original fields and an append-only signed review history. Reviewer identity is self-reported.
- Preserve raw source information, extraction provenance, human confirmation and corrections; inspect the evidence when comparing records.
- Compare supported medication identities, strength, frequency, form, route, dose and duration conservatively. Complex or incomplete instructions remain review items.
- Use a small labeled offline terminology vocabulary, or explicitly choose live RxNorm lookup. Approximate matches remain candidates for confirmation.

Current code runs through the **canonical Python service**. The hosted Worker under `sites/medlens/` is a frozen historical demo with fewer capabilities; it is not the current product backend.

## Quick start: no paid API

Use Python 3.12. From a clone of this repository:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
EXTRACTOR_PROVIDER=mock MEDLENS_ALLOW_PAID_INFERENCE=false .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>. Offline API reference is at `/docs`. On Windows use `.venv\Scripts\python.exe` in place of `.venv/bin/python` and set environment variables through your shell.

You do not need an `.env` file for default operation. If you use one, start from `.env.example`; `.env` is ignored by git. A key alone never enables paid inference. Do not put credentials in frontend files or upload real patient information to a demonstration service.

For a reproducible mock workflow, select a fictional discharge-list fixture and bottle fixture, review every observation, confirm the supported fields, and compare. For text input, one row per medication is supported:

```text
Metformin | 500 mg | twice daily | tablet | oral
Atorvastatin | 20 mg | daily | tablet | oral
```

## Local image recognition

Install Tesseract and its English language data through your operating system package manager. The engine is an optional system dependency, not a paid service and not bundled with MedLens. For example, use `brew install tesseract` on macOS, or `sudo apt-get install tesseract-ocr tesseract-ocr-eng` on Ubuntu. Verify availability with `tesseract --version` and `tesseract --list-langs` (the latter must include `eng`). Then run:

```sh
EXTRACTOR_PROVIDER=local_ocr MEDLENS_ALLOW_PAID_INFERENCE=false .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep the default mock path available for fast, repeatable tests. Local OCR currently uses English only. Input is sent to the local executable through standard input; OCR does not require intermediate image files. See [architecture](docs/ARCHITECTURE.md) and evaluation outputs for the measured scope and limitations.

OCR mistakes can affect names, decimal points, units and instructions. The application must preserve the extracted text and source location and require human review; a recognized name is not proof that a whole medication instruction was read correctly. Scanned PDFs require manual transcription or a clear page image. Complex documents have narrower support than clean single-page label images. The initial three-photo public smoke test extracted 0/4 target name/strength fields into structured records; real-world packaging parsing remains limited. See the Chinese report and evaluation outputs for exact results.

## Development and checks

```sh
EXTRACTOR_PROVIDER=mock MEDLENS_ALLOW_PAID_INFERENCE=false .venv/bin/python -m pytest backend/tests tests -q
.venv/bin/python -m evaluation.run
.venv/bin/python -m evaluation.extraction
.venv/bin/python -m evaluation.vision
.venv/bin/python scripts/check-evaluation-results.py
.venv/bin/python scripts/check-public-release.py
```

Ordinary automated tests do not require paid APIs. Optional local-OCR integration tests use the installed executable; the CI OCR job installs it explicitly. Fixture replay metrics and actual OCR metrics are different reports and must not be combined into a recognition-accuracy claim.

GitHub Actions runs the canonical tests and synthetic release gates, a separate local OCR job, and the frozen Worker checks. These workflows are prepared locally; a successful GitHub-hosted run can only be claimed after the repository is pushed and that run completes.

The earlier synthetic evaluation has 34 reconciliation cases and 24 exact-image replay contracts. Those development cases are not held-out clinical data. See [evaluation methodology](docs/EVALUATION.md) and `evaluation/results/` for actual denominators, failure records and newer results.

## Architecture

Source → bounded parsing / image quality checks → extractor adapter → structured observations and evidence → human review → terminology normalization → deterministic reconciliation → evidence verification → result UI.

The core retains uncertainty rather than guessing. In particular, daily counts and interval schedules are not automatically equivalent; matching ingredients do not establish matching form, route, dose or release characteristics. The system never chooses which source is clinically correct. [Safety policy](docs/SAFETY.md).

Requests are processed without a patient database. That alone is not a privacy or security certification. See [privacy and deployment boundaries](docs/PRIVACY.md) before adapting this research tool to sensitive inputs.

## Repository map

| Directory | Purpose |
|---|---|
| `backend/` | Canonical API, ingestion, terminology, evidence and comparison rules |
| `frontend/` | Current local web interface |
| `tests/`, `backend/tests/` | Regression and independent safety tests |
| `datasets/` | Project-authored fictional fixtures and annotations |
| `evaluation/` | Reproducible evaluation harnesses and scoped results |
| `docs/` | Architecture, safety, privacy, research and decisions |
| `sites/medlens/` | Archived October 2026 Worker demo and its frozen contract |
| `submission/` | Archived competition assets; not the current roadmap |

The [historical public demo](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site) illustrates the older mock workflow. It has not acquired new local capabilities merely because this repository changed. Frontend synchronization into that older runtime is deliberately disabled. Build the frozen archive, if needed, with `bash sites/medlens/scripts/build.sh`; `node scripts/build-hosted.mjs` exits with an explanation instead of overwriting its API/UI contract.

## v0.3 workflow and release

See [deployment and signing](docs/DEPLOYMENT.md), [formative user-study protocol](docs/USER_STUDY.md) and the [v0.3 report](docs/V03_REPORT.zh-CN.md). The study protocol is prepared; no participant study or clinical validation has been completed. Human transcripts never count as OCR benchmark success.

## Contribute and reuse

Read [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [DATA_LICENSE.md](DATA_LICENSE.md). Project-authored code and fictional fixtures use [Apache-2.0](LICENSE). Third-party packages, trademarks and optional terminology services retain their own licenses and terms.

NLM attribution: This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product.
