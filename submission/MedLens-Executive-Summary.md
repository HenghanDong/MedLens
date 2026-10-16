# MedLens

A clearer comparison of medication sources.

MedLens helps people inspect how medication records disagree. The current research prototype accepts source text, supported documents and bundled synthetic image fixtures, then preserves observations and original evidence for human review. Deterministic reconciliation compares medication identity, strength, frequency, route and form. Results identify agreement, differences, possible duplicates and uncertainty without choosing treatment.

The architecture separates extraction from reconciliation. Structured fields, explicit terminology methods and evidence verification make a result inspectable. Human confirmation gates comparison. Approximate terminology candidates and incomplete source coverage remain uncertain. Original evidence remains visible when users correct an observation.

The current default image provider is offline mock replay. It retrieves bundled annotations only for exact known fixture bytes and abstains on unknown images. This is not OCR or model inference. An optional model adapter exists behind explicit provider selection and paid-inference opt-in, but no live-model image accuracy study is claimed.

Evaluation assets include 34 synthetic reconciliation cases and 24 synthetic image fixtures for replay, quality and provenance checks. These are software fixtures, not clinical evidence or a measure of general image-reading accuracy. No clinician assessment, patient outcome study or clinical validation has been completed.

Future work is to evaluate extraction on independently annotated, permitted images and study uncertainty, wording and workflow with clinicians before patient use.

Public synthetic demo: [MedLens](https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site)

MedLens cannot diagnose, prescribe, choose between conflicting instructions or tell a person to change medication. Unresolved differences require discussion with a pharmacist or clinician.
