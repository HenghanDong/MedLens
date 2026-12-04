# Browser verification

Run `node scripts/browser-qa.cjs` with MedLens running at `http://127.0.0.1:8000`, or set `MEDLENS_URL`. The script uses the bundled Playwright module and installed Google Chrome; paths can be overridden by `PLAYWRIGHT_MODULE` and `CHROME_PATH`.

The browser harness exercises the real synthetic demo API and UI, including confirmation gating, preserved original evidence after correction, comparison results, filters, and source evidence disclosures. It intentionally intercepts extraction requests only for service-error and malformed-response checks. Those checks demonstrate frontend recovery, not a successful model or OCR request. It also checks upload focus, JavaScript errors, and mobile horizontal overflow.

Desktop screenshots use 1440 × 1100; mobile screenshots use 390 × 844. Successful runs write screenshots and a machine-readable `docs/screenshots/qa-results.json`.

## Bugs found during inspection

- At 390 px, the hero's intrinsic grid track caused the page to grow to 400 px. Changed the mobile hero track to `minmax(0, 1fr)` and allowed its children to shrink. Rechecked: document width 390 px.
- Generic text-input styling stretched the confirmation checkbox to approximately 785 px on desktop. Added explicit 16 px checkbox dimensions and a fixed flex basis. Rechecked: checkbox width 16 px.
- The upload control was transparent, including its native focus outline. Added a visible outline to its enclosing upload area while focused.

The initial two defects were observed with Chrome against a static frontend server while backend dependencies were being prepared. The static inspection did not establish a passing API integration.

## Integrated run

The full harness passed against the real local server hosting `sites/medlens/worker/index.js` on port 8000. Six screenshots and `qa-results.json` are saved in `docs/screenshots/`. The run verifies the hosted JavaScript API, not the Python backend. No image or PDF extraction success is claimed. Review and mobile result screenshots were also visually inspected: input fields, compact confirmation controls, findings, evidence links, and mobile source-value cards render clearly.
- A later rerun exposed intermittent Google Fonts requests blocking the stylesheet and deferred app startup through CSS `@import`. Fonts now load through an optional, nonblocking stylesheet link, allowing the local fallback fonts and app to appear immediately. The browser harness bounds font readiness and waits explicitly for the demo state instead of unrelated network inactivity.

## Final canonical and public runs

The same eight browser check groups subsequently passed against the canonical Python API at `http://127.0.0.1:8001` and the actual public URL. Python screenshots/results are preserved under `docs/screenshots/python/`; the top-level screenshots and `qa-results.json` are from the public deployed adapter. These runs include actual pasted-text extraction; image/model success remains unmeasured.


## 2026-12-03 — canonical Python v0.3 manual browser checks

Executed against localhost:8020 with real in-app-browser interactions. These are automated software QA actions, not participant results or clinical validation.

- Public licensed Metformin carton → segmentation 3 → zero auto records, two manual association alternatives → select an alternative → save a clearly labeled QA human transcription.
- Locate strength region → spacing correction → second save. Original values and two linked audit events remained inspectable. The downloaded JSON contained two events and an UNCERTAIN finding with `self_reported_human_transcription` and null confidence.
- Full original → top 70% crop, 90-degree clockwise rotation, segmentation 11 → reread completed, zero automatic observations. Previous reviewed source archived; original upload retained for another read.
- Caught and fixed receipt rejection after JavaScript changes numeric `1.0` to `1`; added a JSON numeric-roundtrip regression that also rejects a changed fractional coordinate.
- Reload → fictional demo → review six observations → compare: one frequency difference, two uncertain findings and one source agreement. No current-treatment decision appeared.
- Added bottle fixture → inspect strength: fields and highlighted original appear side by side on desktop; narrow 390-pixel viewport puts evidence above fields. DOM width 390, content width 390 (no horizontal overflow). Reset viewport after checking.

Local screenshots and downloaded QA export are under ignored `artifacts/v3-*`; they contain public/fictional samples only. Older browser automation scripts describe historical checks and are not a substitute for this run.
