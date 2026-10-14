# MedLens research evidence

Research date: 2026-10-14. Scope: focused source review for a hackathon prototype, not a systematic review. The user authorized independent design within an explicit non-treatment boundary. Searches covered NLM/RxNav documentation, AHRQ, FDA, Cochrane and official competitor pages. Sources below were retrieved; no clinical data were collected.

## Workflow and evidence

AHRQ describes medication reconciliation as comparing a current regimen with admission, transfer or discharge orders to find discrepancies. Its MATCH toolkit separates process design, implementation, education and evaluation. MedLens implements the comparison and evidence preparation portion; a person must resolve clinical intent. [AHRQ MATCH toolkit, reviewed 2023](https://www.ahrq.gov/patient-safety/settings/hospital/match/index.html).

Redmond et al. (2018) reviewed 25 randomized trials with 6,995 participants. The certainty of evidence for discrepancy reduction was very low; effects on clinical outcomes were uncertain. This supports careful evaluation, not a claim that MedLens prevents adverse events or readmissions. The review's search ended in January 2018 and is not a current comprehensive evidence assessment. [Cochrane review, DOI 10.1002/14651858.CD010791.pub2](https://doi.org/10.1002/14651858.CD010791.pub2).

A separate 2021 Cochrane review of hospital medication-error interventions reported moderate-certainty evidence for fewer adverse drug events with reconciliation versus no reconciliation, but low-certainty evidence for medication-error reduction. Populations, interventions and review scopes differ from the 2018 review. Neither evaluates this prototype or isolates its specific architecture. [Cochrane, Interventions for reducing medication errors in adults in hospital settings](https://www.cochrane.org/evidence/CD009985_interventions-reducing-medication-errors-adults-hospital-settings).

## Terminology and normalization

RxNorm is an appropriate primary identity vocabulary, with a U.S.-centric coverage limitation. Missing concepts remain unresolved rather than being invented. Concepts may merge or retire; persisted identifiers need version/date provenance. [NLM RxNorm FAQ](https://www.nlm.nih.gov/research/umls/rxnorm/faq.html).

The name lookup API supports exact, normalized and approximate search. Even exact searches may return multiple concepts. Normalized searches can ignore salt differences, so a successful API response is not sufficient evidence of product equivalence. Check ingredient, strength, form and route separately. [NLM findRxcuiByString documentation](https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.findRxcuiByString.html).

Approximate-match scores rank candidates within a result set; they are not documented as calibrated probabilities. MedLens should display candidates for confirmation rather than turn a score into medical certainty. [NLM getApproximateMatch documentation](https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.getApproximateMatch.html).

## Label and image resources

DailyMed supplies company-submitted labeling and includes some products that are regulated but not FDA-approved. Its current in-use labeling can differ from FDA-approved labeling. It is a reference, not proof of patient use or clinical intent. [DailyMed overview and disclaimer](https://dailymed.nlm.nih.gov/dailymed/about-dailymed.cfm).

The NLM RxImage API ceased operation on 2021-12-31; do not build a live image workflow around that retired endpoint. [NLM Technical Bulletin, 2021](https://www.nlm.nih.gov/pubs/techbull/so21/so21_rximage_api.html).

FDA warns that counterfeit medicines can contain different or absent active ingredients. MedLens therefore reads visible label evidence; it cannot authenticate a product or verify its contents from appearance. [FDA Counterfeit Medicine](https://www.fda.gov/drugs/buying-using-medicine-safely/counterfeit-medicine).

## Competitor landscape

| Product/resource | Documented focus | MedLens positioning |
|---|---|---|
| [DrFirst medication history](https://drfirst.com/medication-history-reconciliation) | Medication histories assembled from pharmacy, payer and HIE sources; AI-assisted data mapping and structured instructions | Compare user-provided sources with explicit evidence and abstention; no dispensing network integration |
| [Drugs.com Pill Identifier](https://www.drugs.com/pill_identification.html) | Pill lookup by imprint, shape and color | Reconcile labeled medication sources; loose-pill identification is outside MVP |
| [RxNav](https://lhncbc.nlm.nih.gov/RxNav/) | Terminology browsing and APIs | Terminology infrastructure used within a source comparison workflow |

These are vendor descriptions, not independently verified effectiveness claims. We do not claim MedLens is the first medication-reconciliation system or superior to commercial products. Its proposed demonstration contribution is the visible separation of uncertain extraction from deterministic, evidence-backed comparisons.

## Evidence gaps

No clinical trial, pharmacist validation, patient usability study or external prospective test of MedLens has occurred. Synthetic text/structured cases cannot estimate patient benefit, image extraction accuracy or real-world discrepancy prevalence. Required next steps include licensed realistic imagery, independent pharmacist review, prospectively specified tests and privacy/security assessment before patient-facing clinical use.
