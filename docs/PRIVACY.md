# Privacy and deployment boundaries

This document describes the project architecture and intended handling rules. It is not a HIPAA/GDPR certification, clinical approval or a hosted service's complete legal privacy notice.

## Where information goes

| Path | Data handling |
|---|---|
| Local browser + localhost Python service | Inputs travel from the browser to the service you run; processing takes place on that machine |
| Default mock extractor | Image bytes are compared against the local synthetic fixture registry; no model request is needed |
| Optional local OCR | The installed OCR engine processes the image locally; no model account is required |
| Optional live RxNorm | Drug-name queries leave the machine for NLM; do not place patient identifiers into a medication-name query |
| Explicitly enabled external model adapter | Image content may be sent to the configured external inference service; do not enable it without understanding that provider's handling terms |
| Historical public Worker | Data goes to the hosted demonstration server; use fictional data only, not real medical documents |

JSON export contains source text, metadata and histories, but does not embed uploaded image/PDF bytes. Preserve the original files separately if a later reviewer needs to reopen the pixels.

The current service has no patient database. Request-scoped processing does not mean data never exists in browser memory, process memory, operating-system temporary storage, proxy buffers, crash reports or third-party network infrastructure.

## Application rules

- Keep original evidence separate from corrections and derived fields.
- Keep the current comparison in browser memory; do not silently persist patient data in localStorage, analytics or error trackers.
- Crop/reread retains previous source versions and their review histories in browser memory and JSON exports. “Remove from comparison” removes an active source; archived versions remain until Clear all sources or reload.
- Clearing/resetting a session should remove active and archived sources, results, reviewer labels, local counters and browser object URLs. This is not a secure erase guarantee for the device.
- Local parsing helpers must clean temporary files on completion and error and enforce timeouts and bounded inputs. The local OCR adapter strips image metadata in memory and uses stdin/stdout rather than temporary image files.
- Return generic parser/provider errors instead of source text, credentials or upstream response bodies.
- Do not log request bodies, images, medication observations or credentials. A proxy, host or future telemetry integration needs its own review.
- Disclose optional external lookups before users choose them. A no-database implementation must not be advertised as fully offline when live terminology or external inference is enabled.

## Public repository and reports

Only fictional, project-authored fixtures and permitted benchmark artifacts belong in git. `.env`, `private-data/` and `local-data/` are ignored. The public-source guard checks exclusion and selected secret patterns without opening ignored environment files. It does not prove that historical commits, binary artifacts or every credential format are safe.

Before first publication, review the complete repository history and large/binary artifacts. If a secret was ever committed, remove it from public history and revoke/rotate it through its provider; deleting a current file alone is insufficient. Do not paste secrets into an issue to ask for help.

No real patient images or documents have been adopted as a public benchmark. Additions need documented permission, license, redistribution status and annotation provenance, as described in DATA_LICENSE.md. De-identification alone does not establish a right to distribute.

## Deployment checklist

Before serving sensitive inputs, the operator must decide access controls, transport security, upload and concurrency limits, service isolation, log retention/redaction, incident handling, temporary-file lifecycle and deletion behavior for that specific environment. Do not infer these from a successful local test or the old public demo.

Use fictional data until these operational controls and the clinical workflow have been independently reviewed. MedLens compares source statements; it does not establish which treatment is correct.
