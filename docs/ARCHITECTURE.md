# Architecture

```mermaid
flowchart LR
 A[Source text or synthetic image] --> B[Provenance and quality checks]
 B --> C[MedicationExtractor interface]
 C --> D[Offline exact-hash fixture replay]
 C -. explicit future opt-in .-> E[Model adapter]
 D --> F[Raw fields and evidence]
 E --> F
 F --> G[Human review and confirmation]
 G --> H[Conservative identity and normalization]
 H --> I[Deterministic comparison]
 I --> J[Evidence verification and constrained findings]
```

The default image provider is `EXTRACTOR_PROVIDER=mock`. `backend/extractors.py` defines the `MedicationExtractor` protocol, offline adapter, and future OpenAI adapter. A key alone never enables inference. The model adapter additionally requires `EXTRACTOR_PROVIDER=openai` and `MEDLENS_ALLOW_PAID_INFERENCE=true`; neither is enabled for this phase. No paid inference was run.

The mock adapter hashes actual uploaded bytes and accepts only a unique exact match in `datasets/vision/manifest.json`. It replays canned, field-evidenced annotations and explicitly marks `provider=mock`, `extraction_kind=fixture_replay`, `fixture_id`, and `source_coverage`. It cannot read arbitrary images, and filenames cannot select a transcript. Unknown/unreadable images return no observations. Python applies real Pillow quality heuristics first; fixture membership never bypasses a retake decision.

Text parsing is independent of image providers. UTF-8 files and Python text-layer PDF extraction produce literal evidence. When supplied text overrides an uploaded image, provenance switches to `supplied_text`; the old fixture ID is retained only as upload context. It cannot label a pasted transcript as image replay.

## Comparison and trust boundaries

Strict Pydantic records retain raw name, strength, frequency, form, route, instructions, original quotes, image references/crops, source dates, and capture timestamps. Uploaded content is data, never executable instructions. Edits preserve original evidence and reset confirmation. Confirmation is required but does not establish clinical correctness.

Identity normalization uses a limited labeled demo vocabulary or optional RxNorm exact/normalized search; approximate candidates remain unresolved. Conservative decimal units and timing rules avoid unsupported equivalence. Evidence verification requires complete tokens, relevant field quotes, instruction support, and observation/evidence confidence gates. Unsupported claims become `UNCERTAIN`. Sources marked with incomplete coverage suppress absence claims even when they yielded zero rows. Current intent is never inferred.

## Runtime differences

| Capability | Canonical Python | Hosted Worker |
|---|---|---|
| Text / UTF-8 files | Deterministic parser | Equivalent parser |
| Known image fixtures | Real quality gate then exact-hash replay | Exact-hash replay and disclosed fixture quality annotation |
| Unknown images | Quality/review state; zero invented rows | Review state; zero invented rows |
| Text-layer PDF | Supported | Manual transcription required |
| Model provider | Future double opt-in adapter | No model credentials or paid provider |
| Reconciliation | Canonical implementation | 34-case exact parity verified |

The Worker embeds approved fixture bytes and annotations in its independent Site subtree. The root sync script verifies all image SHA-256 values; the local Site bundler emits one dependency-free ES module. The established Site identity is preserved.

Requests are stateless; there is no patient database. Uploaded bytes are processed in memory, with bounded bodies and row counts. This is an implementation boundary, not a completed privacy, security, regulatory, or clinical assurance. Docker packaging is prepared; daemon-based build verification remains unavailable.

Implementation evidence: `backend/extraction.py`, `backend/extractors.py`, `backend/reconciliation.py`, `sites/medlens/worker/`; verification evidence: `evaluation/results/hosted-parity.json`, `evaluation/results/offline-vision-contract.json`, and both local browser mock QA artifacts.
