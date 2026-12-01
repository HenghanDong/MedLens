> Historical competition snapshot. Current long-term implementation and exact limits: [2026-12-01 report](LONGTERM_REPORT.zh-CN.md).

# Final packaging audit

Independent bounded audit on 2026-10-16. This is a snapshot before final publication/package refresh, not a submission receipt. The reviewer did not read `.env`, use a real model credential, invoke paid inference, publish the site or make declarations for the user.

| Check | Result and evidence |
|---|---|
| Editable deck | `submission/MedLens-Pitch.pptx` exists and contains six slide XML parts. Its finalizer validated package/layout/font policy and Artifact Tool import. The reviewer rendered and visually inspected all six finalized slides |
| Required project description | `submission/MedLens-Project-Description.pdf` exists, contains exactly one page, and rendered cleanly. Purpose, features, offline mock capability and evaluation limits appear in readable text |
| Executive summary | `submission/MedLens-Executive-Summary.md` exists and describes replay, abstention and clinical limits without inventing a team identity |
| Default inference boundary | `.env.example` declares `EXTRACTOR_PROVIDER=mock` and `MEDLENS_ALLOW_PAID_INFERENCE=false`. Backend selection defaults to mock and requires both explicit switches for the model adapter. Hosted health declares paid inference disabled. Frontend blocks file uploads unless server health verifies mock mode. This checks authored configuration/code, not private environment contents |
| Private-file boundary | `git check-ignore` confirms `.env`, `.medlens-pitch-build/build.mjs` and `.runtime312/bin/python` are ignored. `git ls-files --error-unmatch .env` reports no tracked `.env`. The private file's contents were not opened |
| Current code appendix | Existing PDF has 82 pages and 38 identifiable source SHA-256 entries. At this audit snapshot one differs from current source: `scripts/create-vision-dataset.py`. Final regeneration remains required after source edits finish |
| Current project archive | Existing `artifacts/medlens-submission.zip` has 105 entries and lacks `backend/extractors.py`, confirming that it predates phase two. The inspected archive contains no `.env`, Git metadata, environment/dependency directory, private pitch build or `tmp` entries. Final archive regeneration remains required |
| Archive reproduction | `scripts/package-submission.sh` uses `git archive HEAD`. Therefore uncommitted changes cannot enter the archive. Commit the final reviewed source and assets before regenerating and inspecting it |
| Public-release wording | README, STATUS, COMPLETION and SUBMISSION distinguish the earlier public URL from pending offline-image publication. They explicitly say no competition entry has been submitted. Preserve this distinction until a fresh public smoke/browser check and an actual submission receipt support stronger claims |
| Submission form | COMPETITION and submission materials record legitimate Devpost login/join dependency. No authenticated field inventory or eligibility attestation is claimed |
| Video | File exists, but container/playback remediation and validation belong to the browser/video agent. This audit does not mark MP4 playback as passed |

The most recent test totals reported in project status are 102 Python tests and 47 Node tests, with 24 image contracts and 12 comparison pairs. This bounded packaging audit did not rerun those suites. Independent phase-two safety execution and its limits are in `RED_TEAM_PHASE2.md`.

Before marking the package final, regenerate the source appendix and ZIP from the intended final source snapshot, verify all appendix hashes and archive contents, record validated video playback, and update release wording only after the new public build passes smoke/browser checks. Actual Devpost submission remains a separate authenticated action. These are completion checks for work already in scope, not evidence of a clinical or regulatory certification.

## Lead closure after the independent snapshot

The phase-two public release subsequently succeeded from Site source commit `f98b08676b7c765786bc88273ed14ce56fc9347c`; fresh public API smoke and all seven browser groups passed. The video agent remuxed the real recording using built-in Apple tooling and verified an82.308-second1920x1080H.264 MP4 with actual distinct review/result/abstention frames at20/54/70seconds and burned captions. Its final SHA256 is `5c0408bbf4bdb2bbd8fecfd5a1108f5fd27e0d3932c1ee955036eb5edc099d7d`.

The lead regenerates the source PDF after final script edits and the entire-project ZIP from the final commit. `artifacts/release-manifest.json` records the resulting source hash, archive hash, PDF hash audit and forbidden-path audit. The original independent snapshot above is retained honestly; these closure results are lead verification rather than another independent test run. Actual Devpost submission remains blocked by the observed account-login/join requirement.
