# Architecture

```mermaid
flowchart LR
  A[Text / documents / photos] --> B[Capture source provenance]
  B --> C[Quality gate]
  C --> D[Structured extraction]
  D --> E[Human evidence review]
  E --> F[RxNorm identity / ambiguous candidates]
  F --> G[Deterministic comparison]
  G --> H[Evidence verification]
  H --> I[Constrained findings + human review]
```

The API is stateless. Sources and observations travel with each request; there is no patient database. Source records distinguish capture timestamps from source dates. Observations retain raw name, strength, form, route, instructions, frequency and evidence. Normalized values never replace raw evidence.

## Trust boundaries

Uploaded content is untrusted data. Extraction cannot issue instructions to the engine. Image/model failures return review/retake states. User confirmation is required to reconcile an extracted observation; it does not establish clinical correctness. Exact normalized identity and field equivalence are code decisions. Missing or ambiguous values cannot become confident matches. Approximate RxNorm matches remain candidates.

## Components

- `backend/models.py`: strict Pydantic request/response domain records.
- `backend/normalization.py`: conservative strength/frequency interpretation and terminology adapter.
- Backend extraction and reconciliation services: quality/structured observations and deterministic evidence-grounded findings.
- `frontend/`: upload, source review, editable observations, report and evidence details.
- `datasets/synthetic/`: independent specification-derived ground truth.
- `evaluation/`: benchmark runner, results and adversarial fixtures.

## Deployment

Canonical runtime: Python 3.12, FastAPI, static frontend on the same origin. `Dockerfile` provides reproducible packaging. Environment secrets remain outside source control. Any optional hosted adapter is evaluated separately, with parity checks; available deployment infrastructure does not establish clinical or VLM validity.

## Failure handling

Oversized or malformed input is rejected. Unsupported images/documents are review states, not inferred medications. Terminology timeouts are visible and do not silently substitute identities. Findings carry evidence, review status and source values. The interface never selects a prescription or advises dose changes.
