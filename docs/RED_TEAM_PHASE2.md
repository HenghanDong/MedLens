# Independent red team: offline mock extraction

Verified **2026-10-16** by the independent testing/safety role. Owned artifacts: `tests/test_mock_safety.py` and this report. The reviewer did not modify backend implementation, inspect `.env`, use a real API credential, make a paid inference call, register for the competition or submit an entry.

## Result and reproducible scope

Fresh command: `.runtime312/bin/python -m pytest -q tests/test_mock_safety.py`

**22 passed in 0.47 seconds**, no failures, skips or expected-failure markers. All tests install a fake API key, clear provider/paid-inference switches by default and replace the asynchronous network client with a function that fails if constructed. This tests that ambient credential presence cannot activate paid image inference.

The earlier combined run of the phase-one and phase-two independent suites reported **42 passed in 0.52 seconds**. The fresh result above specifically covers the phase-two file; repository-wide and hosted results belong in their respective evaluation reports.

## Adversarial coverage

| Boundary | Independent expectation and verified result |
|---|---|
| Default provider with fake key present | Exact known image uses offline mock replay; no network client is constructed |
| Filename spoofing and re-encoding | Re-encoded pixels with the known fixture filename return no observations; no fixture identity is assigned |
| Byte-hash mismatch | Changed bytes cannot replay the original annotation |
| Registry unavailable or ambiguous | Missing manifest, malformed JSON, empty registry and duplicate matching hashes abstain |
| Uncertain identity/readability | Ambiguous name, cropped name, perspective and glare fixtures emit no medication observations |
| Multiple medications | Two-label and three-row discharge fixtures preserve distinct observations and IDs |
| Confirmation | All replayed rows remain unconfirmed; replay does not authorize reconciliation |
| Low image quality | A small blank image stops before the provider is called and requests a retake |
| Paid provider gating | Calling the paid adapter directly cannot bypass either opt-in switch; opt-in without a key fails before networking |
| Provenance/evidence | Each of the 24 fixture files matches its manifest hash; replay evidence preserves the supplied source ID, original text, image reference and positive bounding boxes within image dimensions |
| Mixed image and supplied text | Returned supplied-text observations do not inherit a fixture-replay attribution |
| Unreadable source absence | An unreadable image with zero observations cannot support medication-only/missing findings against a readable medication list; uncertainty is required |

The 24-image count describes the synthetic manifest corpus audited for hash/evidence integrity. It is not 24 independent model predictions or an image-recognition accuracy estimate. The actual extraction integration checks cover the selected inputs specified in the test file, while the full-corpus evidence test invokes the replay adapter directly.

## Findings and remediation verification

Initial execution of the first 21 tests produced **18 passes and three failures**. Two failing parameter cases represented one image-quality defect; the third exposed incorrect provenance. The implementation owner fixed these; the reviewer reran the unchanged regressions.

| Finding | Initial evidence | Current status |
|---|---|---|
| P2-01: readable white-paper fixtures rejected | `discharge-list` and `multiple-labels` produced zero observations at the quality gate although annotated readable; bright paper exceeded the glare threshold | Fixed. Quality heuristic considers image edge variation, and both integration cases now preserve their expected separate rows |
| P2-02: supplied text inherited image-replay label | A known Metformin image plus supplied Aspirin text returned Aspirin observations while retaining `extraction_kind=fixture_replay` and the Metformin fixture ID | Fixed. Supplied text is attributed as `supplied_text`; uploaded fixture identity is retained separately rather than presented as the observation origin |
| P2-03: unreadable source could imply medication absence | Lead identified the design gap: an unreadable image leaves a source with zero observations, which must not establish absence | Fixed and independently regression-tested. Extraction marks incomplete source coverage, and reconciliation adds those sources to the unresolved set before absence findings |

P2-03 was added as a requirement-derived regression while implementation remediation was underway; this report does not claim a separately captured pre-fix failing test execution for that case. The final pass verifies the blurred-image extraction-to-reconciliation path, with an explicit prohibition on supported medication-only/missing findings.

## Interpretation and remaining limits

These tests substantiate offline gating, annotation replay integrity, selected abstention behavior and provenance handling. The reviewer also inspected the source-coverage and supplied-text changes. The tests cannot prove that an annotation correctly transcribes its pixels, that a bounding box encloses the correct field, that image quality heuristics generalize, or that medication evidence is authentic.

No paid model was invoked. No live VLM extraction accuracy, clinician assessment, patient outcome, treatment safety or direct-model baseline comparison was evaluated. A configured key would not change this evidence: authorization and actual measured inference are separate from configuration. Hosted JavaScript parity and browser behavior require their own verification; the Python results here do not establish either.

The metadata-based coverage guard is a software signal, not proof that a source lists all medications. Manual text is still user-provided evidence, and the stateless request payload is not a tamper-resistant audit history. Results must retain the product boundary: compare what sources say, show uncertainty and original evidence, and leave treatment decisions to appropriate professionals.
