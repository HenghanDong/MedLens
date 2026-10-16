# MedLens hosted worker

This optional stateless JavaScript adapter embeds the canonical frontend and ports deterministic medication comparison, source confirmation, evidence validation, and optional live RxNorm lookup. The canonical local Python service remains in `backend/`.

The hosted runtime supports manual text extraction, UTF-8 `.txt` uploads, and synthetic demonstrations. It has no model credentials, image readability gate, image OCR, or PDF parser. The 24 approved synthetic image fixtures support exact SHA-256 annotation replay only, visibly labeled as mock data. Hosted quality status replays each known fixture annotation; the Worker does not run the Python image quality gate. Unknown images and PDFs return explicit `NEEDS_REVIEW` with zero file-derived observations and incomplete source coverage, which suppresses medication-absence claims. No filename can select a fixture. `/api/health` exposes these capabilities; source metadata records the runtime. Uploaded bytes are processed in memory and not persisted.

Build from this directory using the Sites artifact commands:

```
bash scripts/build.sh
node scripts/validate-artifact.mjs
```

The site builds independently using its tracked `worker/assets.mjs`, `worker/core.mjs`, `worker/index.js`, `worker/fixture-runtime.mjs`, and embedded `worker/fixtures.mjs` files. The repository's `scripts/build-hosted.mjs` syncs the current `frontend/` files and approved fixture bytes into assets, verifies every fixture SHA-256, and adds an explicit hosted capability notice. The site-local `scripts/bundle.mjs` produces a single dependency-free Worker ES module at `dist/server/index.js`, plus the existing `.openai/hosting.json` identity. Preserve that identity.

Verification from repository root:

```
node --test sites/medlens/worker/core.test.mjs
MEDLENS_PYTHON=/path/to/configured/python node scripts/verify-hosted-parity.mjs
```

The parity runner compares exact discrepancy label sets, counts, and input-rejection behavior against canonical Python on the 34 independent synthetic fixtures, writing `evaluation/results/hosted-parity.json`. This tests synthetic comparison behavior, not clinical validity or real image extraction.

Do not store API secrets in the artifact. Demo terminology is intentionally limited. Live terminology uses only RxNorm exact/normalized identity lookups; approximate candidates remain unresolved. The worker does not offer treatment decisions.
