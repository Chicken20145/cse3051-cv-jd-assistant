# SRS reference research

Checked by Codex on 23 November 2026. Use these public references to inform structure, not to claim certification or reproduce a paid standard.

## Sources and applicability

1. ISO/IEC/IEEE 29148:2018, official ISO catalogue: https://www.iso.org/standard/72089.html
   - Official catalogue identifies the 2018 edition as published/current, with revision work underway. This is the reference standard name; Codex has not purchased or reviewed its complete normative text. Say the document is informed by requirements-engineering guidance, not fully conformant/certified.
2. NASA Software Engineering Handbook, SRS guidance: https://swehb.nasa.gov/spaces/SWEHBVC/pages/50888770/5.09+-+SRS+-+Software+Requirements+Specification
   - Public guidance covers an overview; functional, interface, data, performance, safety/security and environment requirements; constraints; qualification methods and traceability. Tailoring is appropriate for a small project. NASA-specific downloadable templates may require NASA access; do not claim a restricted template was downloaded.
3. Texas Department of Information Resources, Software Requirements Specification Instructions, version 1.2 dated 14 January 2008: https://dir.texas.gov/sites/default/files/Requirements%20Traceability%20Matrix%20Instructions.pdf
   - Despite the URL filename, the PDF title is SRS Instructions. It provides a usable public template outline: overview, assumptions/dependencies/constraints, requirements, traceability, references, glossary and revision history. It describes uniquely identified, understandable and verifiable requirements. This is an older practical template, not the latest ISO standard.

## Tailored outline decided by Codex

Document control; introduction/scope; system context and actors; assumptions/dependencies/constraints; functional requirements; data and interfaces; nonfunctional/security/AI quality requirements; planned acceptance scenarios; traceability to M1–M9; separate project process/delivery obligations; open decisions; references/glossary/change control.
Use Vietnamese and concise tables. Each requirement needs an ID, observable obligation, origin/priority, owner and planned verification. Group table-level metadata if it avoids redundant columns.
The course rubric overrides any generic template. Do not copy NASA mission/safety terminology or add enterprise features to fill template headings.
Spec.md is the later executable example/boundary specification; the SRS is the broader product contract. Include enough example acceptance cases to support creating spec.md, but do not claim that file exists or tests have run.
