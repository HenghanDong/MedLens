# Controlled image evaluation set

24 project-rendered, fictional bottle/packaging/discharge images; no real patients, third-party packaging artwork or scraped imagery. The project lead authored the records independently of the extractor implementation and visually inspected all three contact sheets plus the concentration original. Files and annotation hashes are checked by independent tests.

The set contains strengths, intervals, daily-count instructions, brand/generic pairs, a spelling error, a combination product, a modified-release form, concentration denominators, missing fields, repeated records, an undated bottle and literal prompt-injection text. Variants include blur, low resolution, glare, crop, rotation, perspective, low contrast and scan-like stripes. Rendered conditions do not represent actual camera photography or clinical prevalence.

## Separate uses

- `manifest.json` is a **canned demo registry**. Only exact SHA256 byte matches can replay its explicitly supplied observations. Fifteen images support replay; nine deliberately abstain. A filename or visually identical re-encoding cannot match it. Quality gates still precede canonical image replay.
- `gold.json` contains **manual annotations**. The legacy `expected_readable`/`observations` fields are mock-contract expectations. The separate `future_vision_gold` defines literal field targets/readability for a later real vision benchmark. Eighteen images remain legible under manual inspection, including rotated, perspective and striped examples that the mock deliberately refuses. Six are partial/unreliable. Geometric-transform bounding boxes are not annotated.
- `evaluation/vision.py` measures **replay and downstream contracts only**, with network calls forbidden. It does not report OCR/model accuracy. Three valid unknown/re-encoded images must abstain. Twelve image-pair scenarios exercise the core pipeline.

The dataset is small and used during development; it is not a held-out clinical validation set. Confidence in canned annotations is not calibrated model confidence. Project-authored fictional fixtures and annotations are distributed under Apache-2.0; see `../../DATA_LICENSE.md`.

## Future live-extractor protocol

Freeze model/version, prompt, schema and dataset revision before running. Use `future_vision_gold`, not the demo registry. For legible records report exact raw drug/strength/frequency field accuracy, per-field completeness, observation precision/recall, unknown/abstention rate, and unsafe/unsupported additions. Preserve raw predictions and separately evaluate normalization. For partial/unreliable images evaluate abstention and hallucinated fields rather than rewarding guessed drug names. Keep the direct-model comparison on the same inputs and scoring rules. Record provider failures and cost separately. Local OCR evaluations are separate from fixture replay. Optional paid model runs require deliberate opt-in; historical replay results must never be relabeled as OCR/model accuracy.
