# MedLens

**See where medication sources disagree.**

[Open the working demo](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site)

MedLens compares medication lists and labels, preserves the original evidence, and shows agreements, differences and uncertainty. It never chooses a prescription or recommends starting, stopping or changing treatment. **Research prototype; not clinically validated. Use fictional evidence.**

![MedLens source comparison](docs/screenshots/03-desktop-results.png)

## Try it

The synthetic example loads automatically. Review its two sources, inspect each observation, check the confirmation boxes, and compare. Metformin has a frequency difference, atorvastatin matches, and an unclear name remains unresolved. Open “See the evidence” to inspect the original source and normalization method.

The public demo supports pasted text and UTF-8 text files, live RxNorm lookup, deterministic comparison and evidence review. It explicitly abstains from reading photos/PDFs. The local Python application additionally reads text-layer PDFs and provides quality-gated, optional model-backed photo extraction. **No live vision-model accuracy or direct-LLM baseline has been measured.**

## Run the Python application

Requires Python 3.12+.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
cp .env.example .env
./scripts/run-local.sh
```

Open http://127.0.0.1:8000. The local API docs are at `/docs`. `PORT` changes the port. The existing development workspace also has an ignored `.runtime312` environment; the launch script prefers it when present.

The demo needs no key. Optional photo extraction reads `OPENAI_API_KEY` and `OPENAI_VISION_MODEL` from the server environment or local `.env`; the default configured model is `gpt-4.1-mini`. No key belongs in browser code. Images may be sent to the configured provider only when extraction is enabled. Scanned PDFs require a clear page image or manual transcription. Original uploads are not persisted by this application.

For predictable text extraction, enter one row per medication:

```text
Metformin | 500 mg | twice daily | tablet | oral
Atorvastatin | 20 mg | daily | tablet | oral
```

An omitted or `?` field remains unknown. The natural-language parser is intentionally narrow. Corrected fields retain original evidence and can remain unverified when the original quote does not support the correction. Add a separate, accurately transcribed source when needed; confirmation does not establish clinical correctness.

## Architecture

Capture provenance → quality gate → structured extraction → human review → RxNorm / labeled demo terminology → deterministic reconciliation → evidence verification → constrained findings.

- **Probabilistic perception:** optional vision model returns a strict extraction schema. Missing fields stay null; poor quality requests a retake.
- **Deterministic comparison:** exact decimal units, conservative timing rules, identity groups, source coverage and duplicates. BID agrees with “twice daily”; q12h is not assumed equivalent to BID.
- **Evidence verification:** raw fields, including instructions, require complete-token evidence and confidence gates. Unsupported comparisons become uncertain.
- **Independent safety review:** separate role authored adversarial cases and found five issues that are now regression-tested.

FastAPI/Pydantic is the canonical backend. The hosted deployment uses a dependency-free JavaScript Worker adapter, checked against the canonical core on 34 synthetic cases. The frontend uses accessible HTML, CSS and JavaScript. No database or patient account system is included.

## Verified results

| Check | Result |
|---|---|
| Python tests | 66 passed, including 20 independently authored safety tests |
| Hosted Node tests | 43 passed |
| Synthetic reconciliation | 34/34 expected-label cases; label precision/recall/F1 1.00 |
| Confusion counts | TP 14, FP 0, FN 0, TN 156 across five discrepancy labels |
| Hosted/Python parity | 34/34 cases with identical type sets, counts and rejection behavior |
| Text parsing | 12 synthetic cases; all five raw fields exact; 58/60 fields populated as expected |
| Offline demo normalization | 14/14 resolvable terms; 4/18 test names remain unresolved |
| Live RxNorm smoke | Three known identities resolve; one misspelling remains a candidate |
| Browser | Local hosted, Python, and public demo desktop/mobile workflows passed |

These are small, development-oriented synthetic fixtures, **not held-out clinical or real-photo performance**. Zero selected unsafe phrases were found in the benchmark; this is not proof of safety. [Methods and limitations](docs/EVALUATION.md) define denominators and scoring.

## Reproduce verification

```sh
.venv/bin/python -m pytest backend/tests tests -q
.venv/bin/python -m evaluation.run
.venv/bin/python -m evaluation.extraction
node --test sites/medlens/worker/core.test.mjs
MEDLENS_PYTHON=.venv/bin/python node scripts/verify-hosted-parity.mjs
# With the application running and Chrome/Playwright available:
node scripts/browser-qa.cjs
# Separate network checks:
.venv/bin/python -m scripts.verify-live-rxnorm
.venv/bin/python scripts/smoke-deployment.py
```

The browser harness supports `PLAYWRIGHT_MODULE`, `CHROME_PATH` and `MEDLENS_URL`. Unit tests use mocked external services and work offline. `requirements-lock.txt` records tested versions. Two dependency deprecation warnings do not affect the passing test results.

## Deploy

The public Worker deployment is live. `sites/medlens/` contains its independently buildable source; [hosted runtime notes](sites/medlens/README.md) explain differences. Run `node scripts/build-hosted.mjs` after frontend changes, then build/validate the Site before using the supported Sites publishing flow.

A non-root Python container is prepared:

```sh
docker build -t medlens .
docker run --rm -p 8000:8000 --env-file .env medlens
```

The Docker daemon was unavailable in the build environment, so the container build itself has not been verified. Python runtime tests, Worker packaging, and public deployment have been verified.

## Project materials

[Specification](docs/SPEC.md) · [Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/DECISIONS.md) · [Research](docs/RESEARCH.md) · [Data and rights](docs/DATA.md) · [Safety](docs/SAFETY.md) · [Red team](docs/RED_TEAM.md) · [Evaluation](docs/EVALUATION.md) · [Browser QA](docs/BROWSER_QA.md) · [Demo script](docs/DEMO.md) · [Submission prose](docs/SUBMISSION.md) · [Delivery status](docs/STATUS.md)

No competition entry has been submitted; no competition platform, account or eligibility details were provided. Submission prose and real application screenshots are prepared. A public GitHub repository, recorded narrated video, model credentials/evaluation, clinical review and any legal attestations remain external work. No third-party dataset imagery or patient records are included. No open-source redistribution license has been selected for the project.

This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product.
