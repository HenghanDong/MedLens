# Security policy

## Scope and support

MedLens is a research prototype. The current development branch receives fixes; old competition archives and the frozen hosted Worker are historical artifacts, not supported services for sensitive use. No clinical, regulatory or privacy certification is claimed.

## Reporting a vulnerability

Do not publish secrets, patient documents, exploitable payloads against the public demo, or private logs in public issues. Once this repository is on GitHub, use **Security → Advisories → Report a vulnerability** if private reporting is enabled. If it is unavailable, open a public issue containing only a request for a private reporting channel and no exploit or sensitive details. The maintainer must enable private reporting when creating the repository; no reporting address or guaranteed response time is invented here.

Include affected revision, fictional reproduction input, impact, expected behavior and mitigation suggestions through the agreed private channel. Never include real medication or patient records.

## Deployment boundaries

- Bind the development service to localhost.
- Keep model inference disabled unless deliberately configured on a trusted server.
- Never put secrets in browser assets, git history, issue reports or application output.
- A public deployment needs transport security, network-level abuse protection and a documented data handling policy appropriate to its audience.
- Review image/PDF parsers, request limits, timeouts and logging before accepting real documents.

The safety policy in docs/SAFETY.md is separate from vulnerability handling: a software security check does not establish clinical correctness.
