# MedLens actual recorded demonstration

The final video is `../MedLens-Demo.mp4`: an 82.308-second, 1920 × 1080 H.264 video of the genuine browser footage, with visible English captions in a separate band below the uncropped app. It explains the purpose, offline fixture workflow, human confirmation, source comparison, evidence inspection, and unknown-image abstention. The recording is silent. No model output or paid inference is represented.

`original-recording.webm` preserves the original 82.44-second Chrome recording at 1366 × 900, VP8, 25 fps. `medlens-offline-demo.vtt` provides optional captions for the original recording; `poster.png` is a decoded original frame.

`recording-evidence.json` preserves the actual server capability response (`extractor_provider=mock`, `paid_inference_enabled=false`), real extraction provenance and observation counts, and action timeline. `mp4-encoding-evidence.json` records the official Chrome native H.264 encoding metadata and hashes linking the final MP4 to its original recording.

No extra codec or unrecognized software was installed. Playwright's official FFmpeg helper verified the original WebM and extracted its poster, but only supports VP8/PNG. The installed official Google Chrome native MediaRecorder converted playback of the same footage to H.264 MP4 and burned in the caption band. macOS built-in `avconvert` finalized the MP4 container using passthrough, without reencoding. Decoded frames at 20, 54, and 70 seconds were visually inspected: source review, discrepancy evidence, and unknown-image abstention all remain visible, with readable captions.

Reproduce from the repository with `node scripts/record-demo.cjs`, then `node scripts/caption-demo.cjs`. Both scripts use the installed Chrome and bundled Playwright. The offline app must be running for the first command; the captioning command reads only the existing local recording.
