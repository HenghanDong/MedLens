# Data and asset licensing

## Project-authored material

The MedLens source code, project-authored documentation, fictional text records, rendered medication label/package/document images, manual annotations and project-authored screenshots in this repository are distributed under the **Apache License 2.0**, included in LICENSE, unless a file explicitly states otherwise. Attribution and license obligations remain applicable. These fixtures contain no real patients and are not a licensed clinical dataset.

This applies to the controlled corpora under `datasets/synthetic/` and `datasets/vision/`. Registry annotations and benchmark targets have different purposes; a license does not make either a clinically valid reference standard. See docs/DATA.md.

The fixture text can mention drug names and brand names to exercise terminology handling. This does not grant rights to any third-party trademark or imply endorsement. The project-rendered synthetic set contains no third-party packaging photographs. The separate external-image subset below has its own licenses.

## External-image exceptions

`datasets/real-images/` contains three public photographs outside the Apache-2.0 project-authored material license. `images/metformin-box.jpg` is User:Ash's public-domain photograph (current Commons crop by Doc James), `images/metformin-foil.jpg` is SATELIT BM9's CC BY-SA 4.0 photograph, and `images/ibuprofen-tablets.jpg` is Ragesoss's CC BY-SA 3.0 photograph (selected from dual licensing). Original downloaded bytes are retained without project modifications. Their authors, source-page links, license links, hashes, changes, limitations and annotation provenance are recorded in [the manifest](datasets/real-images/manifest.json) and [subset README](datasets/real-images/README.md). Derivatives must observe the applicable attribution/share-alike obligations. Packaging marks retain their own trademark restrictions. No endorsement is implied.

## Third-party components and services

- Python dependencies, Tesseract, browser engines and system fonts retain their own licenses. Tesseract and language data are installed separately and are not bundled in this repository.
- Optional RxNorm/RxNav access is subject to NLM's current terms and any source-vocabulary restrictions. The full RxNorm/UMLS distribution is not bundled. See https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html and https://www.nlm.nih.gov/research/umls/rxnorm/faq.html.
- External research links and citations do not transfer a license to their text, images or underlying datasets.
- No ePillID, MIMIC, retired RxImage/Pillbox, DailyMed image corpus or real patient records have been adopted or redistributed.

## Adding a real-image benchmark

Every added image needs a manifest entry recording source, creator/permission basis, license or consent, redistribution status, capture conditions, annotation provenance, and development/test split. Images that cannot be redistributed must remain outside git and outside public reports. Anonymous-looking medical documents can still contain identifying information; absence of an obvious name is not permission to publish.

The v0.3 screenshot `docs/screenshots/v03-image-workbench.jpg` includes a cropped preview of the public-domain Metformin carton photograph by User:Ash (Commons crop by Doc James), with the MedLens workbench interface. The other v0.3 screenshots show project-authored fictional fixtures. No patient documents appear in these screenshots.

`datasets/external-v2/manifest.json` is a metadata/partial-annotation convenience sample of 50 public Commons candidates, each retaining its source author and license record. Original files are optional downloads under ignored `local-data/`; they are not Apache-2.0 assets or bundled with the source release. Only two were available and visually reviewed for the initial partial probe. See [EVALUATION_V2.md](docs/EVALUATION_V2.md) for incomplete scope and the absence of clinical or held-out validation. Downloading a pending image does not constitute privacy review or permission to reuse it beyond its own license.
