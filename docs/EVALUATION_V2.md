# External packaging expansion — measured 2026-12-03

The target of 50–100 visually curated real images is **not complete**. The frozen Commons convenience sample contains 50 licensed candidates: 43 provisional development and 7 provisional test entries. Two originals downloaded and passed source-hash verification; 48 bounded download attempts failed. An independent query-stripped probe for commons-15981079 returned HTTP 403. Individual HTTP statuses were not recorded for every initial failure.

Both available originals were visually reviewed before this subset's OCR run. Both are in development; **zero test images were evaluated**. No selection, split or parser tuning was based on these predictions. Page-ID hashing does not group related product views; this is not a leakage-safe held-out corpus, a representative English-label sample, or clinical validation.

| Default Tesseract segmentation 6 | Observed |
|---|---:|
| Available, hash-verified, reviewed and evaluated images | 2 |
| Positive partial-field image | 1 |
| Name/strength literal targets | 2 |
| Full literal targets found in OCR transcript | 0/2 |
| Targets found in structured records | 0/2 |
| Images producing no medication record | 2/2 |
| No-readable-field control abstention | 1/1 |

The positive image is a Spanish carton visibly saying `TRIMEBUTINA MALEATO` and `100 mg`; it is an out-of-English-scope stress probe. Partial recovery of the first word does not count as recovery of the complete annotated name. The other image shows tamper seals with blurred/cropped labels and no confidently readable name or strength. Abstention on it does not establish medication absence or the contents of either bottle.

Visual annotations are development-agent pixel inspections, not clinician annotations. No patient study occurred. Association accuracy, full instruction accuracy and human-assisted task success were not measured. Manual recovery never counts as OCR success. Neither 0/2 nor the convenience sample estimates overall English-label performance. Original images remain outside git; license and author records are in the manifest.

## Reproduce

Install the locked Python dependencies and local Tesseract English data. Run `python scripts/download-external-v2.py` to attempt downloads into ignored `local-data/external-v2/`; it verifies original SHA-1 and available SHA-256, records failures separately, and never rewrites annotations or splits. Requests are bounded and require no model provider. Then run `python -m evaluation.external_v2`.

The evaluator scores only visually reviewed entries with matching local hashes. Missing images are reported, not counted as passes or recognition errors. Pending annotations stay excluded even if their images later download successfully. Inspect and annotate new images before evaluating them; group related product views before making a held-out claim. Results are in `evaluation/results/external-v2.json`. The initial three-photo smoke probe and synthetic OCR corpus remain separate datasets and denominators.
