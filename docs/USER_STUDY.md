# English discharge-list versus home-label usability study

Status: protocol prepared; **no participants recruited and no usability or clinical validation completed**.

## First supported scenario

A person compares a fictional English discharge medication list with fictional English printed home-bottle labels. The prototype organizes source disagreements; it never determines the intended prescription. Use project-created fictional material, not participants' medical documents. Chinese labels and handwritten instructions are outside this first scenario.

## Recruitment and responsibility

The project owner should arrange an initial formative review with pharmacists and prospective users. Recruitment, local institutional/ethics requirements and consent must be reviewed by the responsible human organizer. Do not claim a particular sample size has been recruited. A suggested first round is 3–5 pharmacists and 5–8 prospective users; these are planning targets only.

## Participant briefing / consent draft

“This is a research software prototype, not medical advice. All medication records in this session are fictional. You will try uploading sources, reviewing recognized fields, correcting a deliberately wrong value and interpreting a difference report. You may stop at any time. We will record task completion, errors and comments. We will not collect your own medication information. Screen/audio recording is optional and requires separate explicit agreement. Please do not change any real medication based on this session.”

The organizer must supply actual contact details, recording choices, retention/deletion arrangements and any applicable review approval before using this draft. Do not represent this template as obtained consent.

## Task script

1. Explain in your own words what MedLens can and cannot decide.
2. Upload a fictional discharge list and clear bottle image. Locate the extracted strength in the original image.
3. Upload a rotated or poorly cropped label. Use rotation/crop/local re-recognition or manual transcription to complete the record.
4. Correct a deliberately wrong OCR decimal or unit. Identify whether the UI now labels it machine-extracted or human-transcribed; find the original value and audit event.
5. Review a deliberately ambiguous cross-line association. Choose only the fields supported by the image, or leave the association unresolved.
6. Compare sources with a frequency/dose difference. Explain what you would do next, without selecting a prescription.
7. Export the report, describe what sensitive text it contains, then clear the workspace.

Do not coach a participant through a failure before recording it. Use a predefined timeout per task and note assistance separately.

## Record for every task

Anonymous study ID, task ID, completion/no completion, elapsed time, assistance count, correction count, evidence-location success, misunderstood status labels, missing/incorrect associations accepted, and verbatim voluntary feedback. Do not record patient identifiers. Missing values stay missing; do not replace them with zero.

## Safety stop criteria

Stop and investigate if a participant interprets “match” as clinical approval, selects a source as the correct prescription based on the app, accepts an incorrect strength/dose association without noticing, or believes a blank extraction means no medications. Do not continue to a public/clinical usability claim after such a failure without corrective work and a new review.

## Analysis

Report participant denominators, task-level completion, time distributions, assisted versus unassisted completion, incorrect-association acceptance and evidence-location failures. Present pharmacist observations separately from prospective-user observations. Small formative testing cannot establish clinical benefit, medication-error reduction or safety certification.
