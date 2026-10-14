# MedLens hackathon submission

Prepared 2026-10-14. Prepared project prose and verified artifacts; no competition entry has been submitted. No competition portal or eligibility details were specified. The public demo is deployed. Legal attestations remain human-only.

## Project name and tagline

**MedLens — See where medication sources disagree.**

Alternatives considered: “Medication evidence, side by side”; “From messy medication sources to clear review”; “An evidence-backed medication comparison.” The selected wording describes the demonstrated purpose without a treatment or outcome promise.

## Problem

A bottle label, a discharge list and a patient's transcribed instructions can disagree. Medication reconciliation compares such sources to identify discrepancies; clinical resolution still requires context and professional judgment. [AHRQ MATCH toolkit](https://www.ahrq.gov/patient-safety/settings/hospital/match/index.html).

## Solution

MedLens turns source information into reviewed medication observations, normalizes medication identities where supported, and compares fields deterministically. It shows agreements, disagreements, source-only entries, possible duplicates and unresolved information with supporting evidence. It never determines which prescription is correct or tells someone to change treatment.

## How it works

Source capture → quality checks → structured extraction → user review → terminology normalization → deterministic reconciliation → evidence verification → constrained explanation. RxNorm provides live terminology when enabled; a labeled limited offline vocabulary supports reproducible demonstrations. Approximate identities and timing ambiguities remain review items.

## What makes the approach useful

The architecture separates uncertain perception from deterministic comparisons. The interface preserves source context instead of presenting a single unexplained medication list. The project makes abstention visible and treats uploaded instructions as data. This is a design contribution, not a claim of novelty over every medication-reconciliation product.

## Intended impact

The prototype aims to make source disagreements easier to inspect and discuss with a pharmacist or clinician. It has not measured patient benefit, clinician time savings, adverse-event reduction or readmission reduction. Literature about reconciliation cannot establish outcomes for MedLens; Cochrane reports varying certainty across outcomes and interventions. [Redmond et al., 2018](https://doi.org/10.1002/14651858.CD010791.pub2).

## Built with

Python 3.12, FastAPI, Pydantic v2, httpx, Pillow, pypdf, RxNorm/RxNav, and HTML/CSS/JavaScript. The public runtime is a dependency-free JavaScript Worker adapter with exact 34-case parity against the Python core. Local vision extraction uses the OpenAI strict structured-output API when configured; its default model setting is gpt-4.1-mini, and no live model run is claimed.

## Evaluation statement

Use the measured values, run date, revision and case count in docs/EVALUATION.md and evaluation/results. The benchmark uses project-authored synthetic records; it is not a clinical sample. Report reconciliation precision/recall/F1 and case accuracy only with their denominators and label definitions. Keep text extraction, terminology tests and image-model measurements separate.

**Verified results:** 66 Python tests (including 20 independent safety tests), 43 Node tests, 34/34 synthetic expected-label cases, and 34/34 exact cross-runtime parity cases passed. Across five discrepancy labels: TP 14, FP 0, FN 0, TN 156; precision/recall/F1 1.00 on those small fixtures. Twelve text-parsing examples had exact fields; three known live RxNorm names resolved and a misspelling remained a candidate. Public desktop/mobile browser and API smoke checks passed. These are development-oriented synthetic/software results, not clinical accuracy. A direct multimodal-model baseline is “not measured” unless an actual comparable run artifact exists. Missing credentials are a limitation, never a reason to invent values. A zero observed unsafe-recommendation count describes the tested sample only and is not a general safety guarantee.

## Challenges and lessons

Medication identity is not equivalent to ingredient overlap. Strength differs from administered dose; PRN conditions and timing intervals must be preserved; a missing field must not become a confident match. Offline tests make the core reproducible, while live terminology and vision failures must remain visible.

## Limitations

Not clinically validated; no treatment advice; no product authentication; limited offline terminology; U.S.-centric RxNorm coverage; synthetic data do not represent real photo/document distributions. No hospital dispensing-history integration, interoperability deployment or privacy/regulatory certification is claimed. Simple quality checks and evidence verification are limited heuristics.

## Next steps

Independent pharmacist review; licensed realistic label/document imagery; held-out image and baseline evaluation; source correction provenance review; accessibility/usability testing; deployment privacy/security assessment; broader terminology coverage. Expand scope only after core evidence and abstention behavior is reliable.

## Links and release checklist

| Item | Truthful readiness requirement |
|---|---|
| Repository URL | Add the actual public repository URL after publication; local workspace alone is not public hosting |
| Public demo URL | [Deployed and smoke-tested MedLens](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site) |
| Demo video | Record the rehearsed script in docs/DEMO.md with real application footage |
| Screenshots | Six real application captures in docs/screenshots/ |
| Tests / evaluation | Link the final report and artifacts, include sample size and synthetic designation |
| Model baseline | Mark unmeasured unless credentials and recorded inference results exist |
| Safety | Include docs/SAFETY.md, remaining failures and no-clinical-validation statement |
| Data rights | Include docs/DATA.md; publish only fictional project-authored assets |
| Legal attestations | Owner must accept competition terms, rights attestations and any consequential statements |
| Secrets | Verify no credentials or real patient documents appear in repository, UI, video or logs |

## Attribution

This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product. [RxNav terms](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html).
