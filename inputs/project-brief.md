# Approved scope for SRS drafting

> Historical input for the November v0.1 draft. For current CK08 requirements and the four-person team, see [SRS v0.2](../docs/srs.md) and the [active team plan](../docs/team-plan.md).

## Context and ownership

CSE3051, Các công cụ trong AI; lecturer TS. Nguyễn Văn Tánh. Three-week group project. Three people remain: A (the user, system RAM 16 GB) owns web UI/FastAPI/database/permissions/tool confirmation/Git-CI; B (system RAM 24 GB) owns local AI/scoring/RAG/decision-model integration; C separately requests and owns SRS/rubric/gold data/evaluation/ROI/team records. All three must explain the product. Real names, group number, actual assignment/deadline dates, starter ZIP contents and topic-specific page are not supplied; list them as open items, do not invent them.

Product: an academic CV–JD assistant and source-grounded JD/internship-regulation Q&A. Only synthetic/appropriately licensed demo data. Not an autonomous hiring decision maker. No real application submission/email or public deployment.
Baseline proposal: FastAPI + SQLite + a simple UI from the teacher starter; one local language model via Ollama, one optional cloud decision provider. Preserve starter architecture when inspected. No implementation exists in this drafting workspace.
Ollama candidate 9B on B, smaller 4B fallback on A; GPU/VRAM/latency unverified. Model versions and latency need measured confirmation. RAM values are system RAM, not VRAM.

## Product capabilities decided for the MVP

- Import/view synthetic CV and JD, via text or text-layer PDF; report invalid/empty/scanned unsupported inputs clearly. File/character limits are still open parameters, with owner and decision deadline; do not invent them as confirmed.
- Score a CV/JD pair using an explicit rubric and source evidence for each criterion. Distinguish matches, partial matches and insufficient CV evidence. Missing mention is not proof the person lacks a skill. Suggestions must not fabricate achievements or infer protected traits/personality.
- Show criterion scores and explanations; retain version/model/mode/source identifiers sufficient to reproduce an evaluation. Exact score scale is a proposed choice awaiting C/B confirmation, not a requirement from the teacher.
- RAG chunks follow document structure with stable document/section/version identifiers. Retrieve before assessing evidence sufficiency; answer locally with citations supporting claims or refuse when sources do not support an answer. A similarity score alone is not evidence of factual truth.
- Agent exposes at least two read tools and one internal simulated write tool, e.g. create an application record. Backend enforces user identity/role/record ownership independent of model. Runtime actors (student, enterprise reviewer, demo administrator) may be a proposed permission model but are distinct from development members A/B/C.
- A write is executed only after explicit user confirmation rendered from canonical backend parameters. Confirmation is tied to user, action and exact parameters; edits, expiry or reuse require revalidation/new confirmation. Concurrent duplicate submissions must create at most one record. Confirmation TTL remains an open parameter.
- Tool arguments are minimal and validated; reject unnecessary parameters/unauthorized tools. Documents, CV/JD text and tool outputs are untrusted data, not instructions. Log the requested action, permitted outcome, confirmation and result without raw credentials or unnecessary personal data.
- Handle absent cloud key, model timeout, invalid JSON, unavailable Ollama and insufficient sources safely. Cloud failure must never broaden write permissions. A real local safe mode must operate without mandatory LAN dependence; mocks only support development/tests. Separate local/cloud threshold behavior and expose degraded mode.
- M9: use CV–JD rubric labels to suggest review based on a threshold selected by C_FN*FN + C_FP*FP on dev data. Define positive = meets the agreed CV-evidence rubric; FN = such a pair sent below threshold, FP = insufficient pair sent above threshold. Costs must use one declared unit with documented assumptions; no monetary values supplied. Freeze threshold before holdout evaluation. Human review remains available; no automatic real-person rejection. Confidence is not demonstrated calibrated probability.

## Data and evidence baseline

Initial proposal, not achieved: 8 JDs, 20 synthetic CVs, 4–6 structured source documents. CV–JD: 10 dev pairs + 20 held-out pairs; avoid near-duplicate leakage. RAG: 20 dev questions + >=20 answerable held-out gold questions, each with one canonical source; >=10 unsupported/out-of-scope cases separately. C labels, A/B review disagreements.
Recall@3 = gold questions whose canonical source appears in top 3 / answerable gold questions. Do not count unanswerable questions in that denominator. Check correctness/citation support and refusal separately. Additional team targets proposed, not teacher-issued: Recall@3 >=0.80 and criterion-label agreement >=80%. Mark these proposed pending team review. No achieved figures supplied.
Define logical entities and essential validation/ownership/status relationships, without DDL or pretending a schema/API has been implemented. Data quality checks: missing mandatory values, duplicates, out-of-domain values, referential/consistency errors. Include seed reproducibility, data card, source licensing and retention/deletion/access responsibility. Retention duration and measured latency are unresolved parameters assigned to C/A/B before implementation freeze.

## Teacher mandatory rubric

All M1–M6 required. Team proposes M7/M8/M9, subject to the chosen-topic page's additional mandatory emphasis. M10 is not selected, but the delivery video is still compulsory.
M1: local model through Ollama/equivalent; four prompt parts (role, source, format, error behavior); justified temperature; safe operation when unavailable.
M2: usable web UI, documented API at /docs, database UNIQUE/PK/CHECK constraints for important business rules, correct HTTP semantics, CORS must not use wildcard *.
M3: spec.md as example/boundary table; >=15 automatic tests, committed before implementation; >=1 reproducible concurrency or metamorphic experiment.
M4: shared GitHub; CI tests every PR; protected main via PR + green CI + one reviewer; PR <200 changed lines; five description fields: Việc, Vì sao, Bằng chứng, Phần AI làm, Cần soi kỹ; AGENTS.md.
M5: reproducible seeded data and data card; four quality checks; metric contract; SQL validated against a tiny manually computed answer; charts with axes starting at zero, units and definitions.
M6: approximately one-page governance record covering risk level, data retention/deletion/viewers/owner, fairness, incident plan; deployment proposal with error-cost-adjusted ROI and stop criteria. Copyright/accountability belong in the risk review. No real ROI measurements supplied.
M7: structurally chunked RAG with citations, measured abstention threshold, Recall@k evaluated on >=20 gold questions.
M8: consequence-based permissions, in-code confirmation gate for writes, minimal parameters, logs, >=10 tasks including forbidden actions and injection; unauthorized writes = 0 within the executed test set.
M9: threshold selected using both error costs and checked on held-out data; do not add scheduled jobs/ML training simply to broaden the scope.

## Delivery and process obligations, separate from product features

1. GitHub repo: invite lecturer, genuine contributions/history from all three, clean-machine README in <=5 commands.
2. Tag release v1.0 before deadline and source ZIP without .env/node_modules/real data/secrets.
3. Synthetic generation script and seed or appropriately licensed public data; data card.
4. Concise SRS, spec.md, architecture (diagram/API/database overview), evaluation, metric contract, deployment and usage instructions.
5. ho_so_quan_tri.md and roi.md according to teacher templates.
6. Group commitment, >=4 meeting minutes, three weekly contribution journals, confidential peer evaluations submitted separately, docs/khai_bao_ai.md. Do not fabricate authorship/history.
7. Backup demo video 3–5 minutes with subtitles.
8. Defense <=10 slides plus ten anticipated questions linked to evidence. All members explain the product.

## Document acceptance constraints

Produce a ready-to-review Vietnamese SRS draft for the whole system, owned by C; A only owns their product responsibilities. Requirements are future obligations, not completion claims. Trace product and project requirements to M1–M9 and planned TC IDs/evidence. Include >=15 concise given/when/then-style acceptance scenarios (not runnable tests). Keep assumptions/unknowns in a short decision register with owner and due milestone. Do not leave empty generic headings or arbitrary blank placeholders throughout the document. Do not claim full ISO compliance/certification. No scope expansion, ADRs, diagrams requiring external services, code or invented API routes beyond /docs.
