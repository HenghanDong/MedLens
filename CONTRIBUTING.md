# Contributing to MedLens

MedLens is an evidence-preserving medication-source comparison research tool. Contributions must preserve the boundary in [SAFETY.md](docs/SAFETY.md): the software reports source differences and uncertainty; it does not choose treatment.

## Development

1. Use Python 3.12 and create a virtual environment as shown in the README.
2. Install `requirements-lock.txt`. No model account, model key or paid inference is required.
3. Set `EXTRACTOR_PROVIDER=mock` and `MEDLENS_ALLOW_PAID_INFERENCE=false` for ordinary tests.
4. Run `python -m pytest backend/tests tests -q`. Run the relevant evaluation modules for behavior changes.
5. Use a `codex/` branch or another descriptive feature branch and submit a focused pull request.

Optional local OCR requires the separately installed Tesseract executable and English language data. Tests for that external executable may skip when unavailable; CI includes a separate job with the engine installed.

## Changes and review

- Preserve raw evidence, original source, and correction provenance.
- Add a regression case for an actual bug. Include a failure description and test outcome in the pull request.
- Keep name normalization separate from dose/form/route equivalence. Approximate drug-name matches remain candidates.
- Do not weaken uncertainty gates merely to increase benchmark scores.
- Report dataset sizes, exclusions and failures; do not describe synthetic tests as clinical validation.
- New runtime behavior belongs in the canonical Python service. The archived Worker is a frozen historical demo; do not mirror new features into a second independent core.
- Maintain accessible keyboard controls and escaped user-supplied content in the frontend.

## Data and privacy

Use project-authored fictional cases. A third-party dataset contribution needs its source, exact license, redistribution permission, and privacy review documented before inclusion. Do not send us real patient data, credentials, private screenshots or identifying logs in an issue or pull request.

## License

Project-authored code and bundled fictional fixtures are licensed under Apache-2.0 as described in LICENSE and DATA_LICENSE.md. Only contribute material you have permission to distribute under these terms. Third-party packages and reference services retain their own licenses and terms.
