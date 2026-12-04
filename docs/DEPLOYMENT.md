# Canonical deployment and release operations

Serve the canonical Python service and matching frontend together from the source checkout/release. The historical Worker is not the current backend. Bind localhost for development; use a reviewed reverse proxy with TLS and access control before handling sensitive material. The in-process request quota is per worker, keyed by the directly connected client; do not treat it as a distributed or trusted-proxy rate limiter. Apply an explicit shared perimeter limiter for multi-worker deployments.

## Receipt keys and multiple workers

Without configuration, evidence receipts use an ephemeral key per process. Restarting or routing to another worker invalidates those receipts and requires re-extraction. For a controlled multi-worker deployment, supply the **same** `MEDLENS_EVIDENCE_SIGNING_KEY` to every worker through the host's secret manager. It must have at least 32 UTF-8 bytes; use cryptographically random secret material. Never place it in source, browser configuration, command arguments, logs or a public example. Health exposes only configured/ephemeral mode, never the key.

A configured key provides receipt integrity across workers/restarts. It does not authenticate the human reviewer, certify OCR accuracy, or prove document authenticity. Rotate by replacing the key on all workers together: old receipts intentionally fail closed; users must re-extract/review. Graceful overlapping key rings are not implemented. Keys and signing context must not be shared between unrelated deployments.

## Installation and distribution

`pip install .` installs the reusable backend library and dependencies. The full web application intentionally runs from the source release, because frontend and licensed datasets are adjacent source assets. Use the locked requirements for reproducible application environments. Version comes from `backend/version.py`; the API and package should use the same version.

For a local committed snapshot, run `python scripts/package-release.py`; it verifies source candidates and emits the versioned archive, checksum and exact-revision manifest under ignored `artifacts/`. Commit all reviewed source files first.

A tagged GitHub workflow builds a source archive, scans source candidates, runs regression checks and attaches the archive plus SHA-256 checksum to a draft release. It requires a real pushed repository/tag and GitHub Actions execution. Prepared workflow files are not a completed remote release. Source archives exclude competition assets through `.gitattributes`; source history is not rewritten.

Dockerfile installs the local OCR engine and runs as a non-root user. A Docker client was present during development, but its daemon was unavailable, so no successful container build/run is claimed. Review OS-level isolation, CPU/memory limits, logging and access controls for the actual host.

## Executed checks — 2026-12-03

A new isolated Python 3.12 virtual environment successfully installed every locked dependency from official PyPI. The full source suite passed **243 tests** (two upstream deprecation warnings), and `pip check` found no broken requirements. The 0.3.0 backend wheel built successfully, was installed into that clean environment, and imported outside the source directory with a frequency-normalization control. This verifies the library package; the full web app still uses its source assets. Exact machine evidence: `evaluation/results/install-release-v03.json`. Docker daemon and remote GitHub execution remain unverified.
