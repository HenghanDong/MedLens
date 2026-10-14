# Project status

Updated 2026-10-14.

The public demo is deployed at [MedLens](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site). Deployment smoke checks and public desktop/mobile browser QA passed. The canonical Python service and independently buildable hosted JavaScript adapter are implemented. Both preserve source evidence, require explicit observation confirmation, compare deterministically, and retain unresolved identities for review.

The hosted demo supports pasted text, UTF-8 text files, the fictional demo, and optional live RxNorm. Image/PDF reading is unavailable there and is disclosed before uploading. The local Python service supports PDF text and optional vision extraction when credentials are configured. No model key is included.

Verification: 66 Python tests passed, including 20 independent safety tests; 43 Node tests passed; all 34 synthetic reconciliation fixtures passed and matched exactly across runtimes. Twelve text extraction cases and 18 demo terminology cases behaved as specified. Four live RxNorm checks passed. See `docs/EVALUATION.md` and the actual artifacts in `evaluation/results/` for definitions and limitations.

No competition platform was specified, so no competition submission was made. No GitHub credentials were supplied, so no remote repository or pull request was created. The Docker CLI is present, but its daemon was unavailable, so the container build remains unverified. These are not prerequisites for the working public demo.

## Top five remaining risks

1. **Clinical generalization:** Hand-specified synthetic cases and a small vocabulary do not represent real medication lists, handwriting, mixed products, or clinician workflows. Independent real-world evaluation is still needed.
2. **Document extraction:** Public image/PDF extraction is unavailable. The local vision path has mock coverage but no credential-backed real-image benchmark or direct-LLM comparison.
3. **Identity and instruction coverage:** Approximate names, combination products, concentrations, modified release forms, and complex instructions may remain unresolved. Live RxNorm depends on network availability and can be slow across many distinct names.
4. **Current intent and source completeness:** Agreement does not establish a correct regimen; apparent absence does not establish discontinuation. Confirmation cannot replace pharmacist or clinician review.
5. **Operational readiness:** The prototype has not undergone clinical, security, privacy, accessibility, load, or production operations validation. Use fictional data in the public demo; do not treat stateless handling as a complete privacy assurance.
