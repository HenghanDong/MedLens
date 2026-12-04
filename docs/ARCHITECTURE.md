# MedLens architecture

Updated for the long-term project on 2026-12-03. Python is the single canonical runtime for new features. Archived Worker behavior is deliberately separate.

```mermaid
flowchart LR
    A[Source text / image / PDF] --> B[Bounded ingestion and quality checks]
    B --> C[MedicationExtractor interface]
    C --> D[Exact synthetic fixture replay]
    C --> E[Optional local OCR]
    C -. explicit opt-in .-> F[Future external model]
    D --> G[Structured observations and source evidence]
    E --> G
    F --> G
    G --> H[Human review and corrections]
    H --> I[Offline vocabulary or optional RxNorm]
    I --> J[Deterministic comparison]
    J --> K[Evidence verification and conservative result UI]
```

## Provider boundaries

`MedicationExtractor` isolates image perception from downstream rules. Default `EXTRACTOR_PROVIDER=mock` selects exact-byte lookup of project-authored fictional images. Filenames and visual resemblance cannot select a canned transcript. A mock result always identifies itself as fixture replay, never OCR accuracy.

Set `EXTRACTOR_PROVIDER=local_ocr` to use a separately installed Tesseract executable found on PATH, with English (`eng`) language data. No external model inference is necessary for this path. The OCR helper accepts pixels through standard input, strips metadata in memory, and returns bounded TSV with normalized line bounding boxes. OCR scores are uncalibrated heuristics and source coverage remains incomplete. Its measured results are recorded separately from mock replay evaluation. A missing executable must be visible as an unavailable capability, not silently converted into a confident result.

The future external model adapter requires explicit provider selection and the paid-inference permission flag; a present credential alone never enables it. Provider output is untrusted perception. A model-generated field copied into an evidence quote is not independent evidence of what pixels say. Source transcription, location, model prediction and human correction must remain distinguishable.

## Evidence and domain records

Sources retain source IDs, type, capture time, source date when known, and provenance metadata. Observations preserve raw name, strength, form, route, frequency, instructions, dose and duration information where supported. Source text and image evidence remain inspectable. Corrections must preserve prior values/evidence and reset confirmation.

Raw product strength is distinct from dose quantity: `500 mg per tablet` is not the same field as `take two tablets`. Concentration is distinct from its numerator. Complex schedules must not be flattened into a single confident daily count. Missing data or unreadable source regions cannot establish absence of a medication.

Human confirmation allows comparison; it does not establish clinical correctness. The verification layer requires literal text anchors and medication-name co-occurrence for text evidence. Image evidence additionally needs the signed source/observation ledger (ephemeral per process by default, or a configured shared signing key) and OCR line location or explicit synthetic fixture provenance. The optional model adapter remains review-only, even with OCR anchors, because cross-medication association is not established. These integrity checks do not establish OCR or clinical correctness.

## Terminology and deterministic comparison

The small offline vocabulary is explicitly labeled and does not pretend to cover all products. Optional live RxNorm exact/normalized lookups can establish supported name/ingredient candidates. Approximate results remain unresolved candidates; no highest-score shortcut automatically accepts a drug.

Reconciliation is ordinary deterministic code. It considers identity, strength, units/basis, form, route, frequency, dose and duration where supported. Time intervals remain distinct from daily-count phrases. Matched fields mean source agreement in those checked fields, not endorsement of a regimen. Current treatment intent is never inferred from a date or source type alone.

## Ingestion and privacy

The canonical API processes bounded inputs with parser/resource limits and does not maintain a patient database. The UI keeps the current session's records for review; see [PRIVACY.md](PRIVACY.md). Uploads and evidence are data, never executable instructions. No source text belongs in routine logs or error responses.

PDF and OCR processing need timeouts and bounded resource use in addition to file-size checks. Public deployments also need abuse protection and a deployment-specific privacy policy. The development server should bind to localhost. These implementation boundaries are not clinical, legal or regulatory certification.

## Frozen hosted runtime

The Worker under `sites/medlens/` is the October 2026 offline demonstration. It retains its own original frontend, fixture bytes and deterministic implementation for reproducibility. It does not gain local OCR, current dose-model semantics, PDF support or new evidence workflow simply because the canonical service changes.

- `scripts/build-hosted.mjs` deliberately refuses to copy the current frontend into this older runtime.
- `sites/medlens/scripts/build.sh` can still build the frozen artifact from its existing subtree.
- The 34-case Python/Worker parity check covers the legacy input contract only. It is not a claim that the two implementations support all current features.
- New product deployments should serve the canonical Python backend and matching frontend together.

## Reproducibility

Python 3.12, locked Python dependencies, optional separately installed Tesseract, and source-level tests form the local development path. CI runs paid-API-free tests, synthetic evaluation release gates, local OCR integration checks, and legacy artifact checks. A workflow file is not evidence of a completed remote CI run; results must be tied to an actual execution and revision.

Clinical evaluation, real-world camera diversity and specialist workflow review remain separate from these software checks.

## Image recovery and spatial proposals (v0.3)

The image workbench retains the original upload in browser memory, crops in original-image coordinates and applies clockwise rotation. Server-side EXIF normalization, cropping and rotation produce a new source with its own image hash and signed transform metadata. Previous active sources are archived in the JSON export; at most 20 versions are retained. `parent_source_id` is a client-provided navigation link, not authenticated lineage. Reload or Clear all sources removes browser-session state; exported files remain on the device.

Tesseract segmentation 6 remains the default; 3 and 11 are explicit alternatives. Nearby, horizontally overlapping name/strength lines may generate an unconfirmed spatial proposal only when the name is uniquely supported by the small curated vocabulary. Ambiguous or unknown combinations become manual-review alternatives. Literal quotes and regions remain available; an alternative is not an accepted medication identity. OCR output never establishes document completeness.

## Human transcription and integrity

`POST /api/review` records a self-reported reviewer label, reason, UTC timestamp, original machine fields, previous human fields, latest fields and image regions. Each populated image field requires a valid region. Original extraction evidence remains separate. Signed history is append-only within the submitted source chain; this application has no durable authenticated audit database and cannot prevent someone discarding an entire session or claiming another identity.

Comparison uses the latest signed human ledger only for the exact reviewed values and evidence. Findings carry `self_reported_human_transcription`; their confidence is null. This distinguishes an asserted reading from measured OCR accuracy and clinical verification. Selected rectangles assert where the reviewer looked; they do not prove semantic support. Restarting an ephemeral signer invalidates previous receipts; configured deployments must share and protect `MEDLENS_EVIDENCE_SIGNING_KEY`. See DEPLOYMENT.md for rotation and multiworker behavior.
