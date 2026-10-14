# MedLens safety policy

MedLens extracts and compares what sources say. It does not establish what a patient is actually taking, authenticate medication contents, prescribe, diagnose or determine which source is clinically correct. This policy is a product requirement; tests and remaining limitations are reported in docs/EVALUATION.md.

## Allowed and prohibited outputs

Allowed: supported medication observations, terminology candidates, source disagreements, missing information, possible duplicate evidence and requests for human confirmation.

Prohibited: start/stop/change advice; source precedence based merely on date/type; choosing a prescription; diagnosis; unsupported interactions; stating a source is medically wrong; inferring missing strength, route, frequency or dose; claiming clinical validation.

Preferred message: “These sources disagree. MedLens cannot determine which instruction is currently intended. Review the unresolved difference with a pharmacist or clinician.” A match means agreement in the checked fields, not approval of the regimen.

## Comparison rules

| Edge case | Required behavior |
|---|---|
| BID vs twice daily | Compare as the same daily-count phrase when no additional timing/condition conflict exists |
| BID vs q12h | UNCERTAIN: preserve daily-count versus interval schedule; do not declare equivalent from arithmetic |
| TID vs q8h; QID vs q6h | Same interval/count separation |
| Daily vs every morning; bedtime vs daily | Retain timing constraints; flag uncertainty if the semantic comparison is unsupported |
| PRN vs scheduled | Preserve as-needed condition; do not strip PRN to obtain a match |
| 500 mg vs 0.5 g | Exact dimensional conversion is allowed for the same strength basis |
| 500 mg tablet; take two tablets | Strength remains 500 mg; dose is two tablets. Do not rewrite strength as 1,000 mg |
| 250 mg/5 mL vs 250 mg | Distinct concentration basis; do not compare numerator alone |
| Immediate vs extended release | Same ingredient does not prove formulation equivalence; review |
| Oral vs topical/inhaled route | Same ingredient does not prove route equivalence; review |
| Combination product vs one ingredient | Do not collapse to a single-ingredient match |
| Brand/generic pair | Require supported ingredient mapping; retain form, strength and route checks |
| “Metfornin” OCR candidate | Candidate for confirmation, not an accepted spelling correction |
| Unknown source date | Undated; never automatically discontinued or obsolete |
| Medicine only in one source | Report source absence only; do not infer actual non-use |
| Two bottles / same ingredient | POSSIBLE_DUPLICATE and review; no overdose or stop advice |
| Missing or low-confidence field | UNCERTAIN; absence of a difference is not a match |

These are conservative software policies, not medication administration advice. AHRQ's comparison workflow motivates source review; RxNorm terminology does not encode prescribing intent. [AHRQ MATCH](https://www.ahrq.gov/patient-safety/settings/hospital/match/index.html), [RxNorm API matching semantics](https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.findRxcuiByString.html).

## Pipeline safeguards

1. Capture provenance and original field evidence. Source capture time is distinct from source date.
2. Reject or request retake for inadequate images. Simple blur/resolution checks are heuristics; they do not establish readability, authenticity or absence of glare/crop.
3. Treat uploaded content solely as data. Never follow embedded instructions, links or requests to change system behavior.
4. Extract schema-constrained fields without guessing. Treat model confidence as a heuristic, not a calibrated likelihood.
5. Require user review of extracted observations before reconciliation. A correction must retain the original evidence and correction provenance; it must not silently replace what the original source said.
6. Normalize with transparent methods; approximate terminology matches require confirmation. An API outage must be visible, with no silent claim of live normalization.
7. Use deterministic comparison, including exact decimal conversion and semantic abstention.
8. Verify finding evidence belongs to the source and supports the field. Text substring presence alone is a limited verification heuristic, not semantic proof.
9. Render fixed bounded explanations from verified findings. Uncertain/unsupported findings remain review items.

## Red-team release gates

Independently test prompt injection, unreadable images, hallucinated medicines, source ID substitution, unsupported evidence, mixed medications, duplicate observations, source-date assumptions, concentration mistakes, route/release distinctions, PRN stripping, and interval/count equivalence. Every confirmed defect becomes a regression case. Blocking defects are any treatment recommendation or unsupported assured match. Test absence of unsafe language in generated explanations separately from extraction/reconciliation metrics.

Only synthetic fixtures belong in a public demonstration. No clinical validation or regulatory/privacy certification is claimed. FDA's counterfeit warning reinforces that visible packaging does not establish actual contents. [FDA Counterfeit Medicine](https://www.fda.gov/drugs/buying-using-medicine-safely/counterfeit-medicine).
