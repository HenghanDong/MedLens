# Permitted external-image smoke subset

Three public photographs are kept separately from the project-rendered synthetic images. The image bytes are **not in the mock fixture registry**. Source, attribution, selected license, SHA-256, exact changes, capture conditions and manually visible partial fields are recorded in `manifest.json`.

| File | Creator | License | Scope |
|---|---|---|---|
| `images/metformin-box.jpg` | User:Ash; current Commons crop by Doc James | Photographer's public-domain dedication | English carton with visible name, strength and form |
| `images/metformin-foil.jpg` | SATELIT BM9 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | Indonesian foil, repeated words and glare; outside the English-only supported scope |
| `images/ibuprofen-tablets.jpg` | Ragesoss | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | Negative control: loose pills carry no visible medication name or strength |

Original source pages: [Metformin carton](https://commons.wikimedia.org/wiki/File:Metformin_500mg_Tablets.jpg), [foil](https://commons.wikimedia.org/wiki/File:Metformin_Obat_Deabetes.jpg), [tablets](https://commons.wikimedia.org/wiki/File:200mg_ibuprofen_tablets.jpg). These files retain the downloaded original bytes. Photographs and any derivatives keep their individual license obligations; they are excluded from the repository's blanket Apache-2.0 claim. Names, packaging marks and trademarks imply no endorsement and grant no trademark license.

Visible fields were recorded by inspecting image pixels before running OCR. Medication identity must never be inferred from a filename, source-page description, pill shape or imprint. In particular, the pill photo's filename does not establish an observable drug name or strength. No frequency, route or dose was fabricated from packaging quantity or form. No visible patient identifiers were observed. These are public packaging/pill photographs, not clinical patient records.

Run `python -m evaluation.real_images` with Tesseract English data installed. The result separates (1) literal name/strength availability in the OCR transcript, (2) structured field extraction, and (3) full upload API behavior including the quality gate. Form is recorded as annotation context but excluded from the primary two-field recall denominator. Values are case-folded and whitespace collapsed for comparison. No parser or OCR parameters were tuned against this subset.

This tiny convenience sample is a development smoke test, not a representative or held-out benchmark, independent clinical validation, or a safety certification. Failures remain in the result file; a safe abstention is not counted as successful text recognition.
