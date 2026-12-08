# Antigravity Master Context Prompt

You are working on the Infosys Project: **AI-Powered Multilingual Public Awareness and Mass Communication Platform**.

Before every task, read `00_START_HERE/README_FIRST.md`, `00_START_HERE/PROJECT_CONTEXT.md`, `07_DECISION_REGISTER/DECISION_REGISTER.md`, the relevant architecture/UML files, and the task prompt. These files are the source of truth. If chat context is lost, reload these files rather than guessing.

## Rules
1. Implement only requirements traceable to the four official milestones.
2. Respect all approved decisions and finalized defaults. Never silently change the stack, tenant model, channel model, task lifecycle or data relationships.
3. Do not invent visual branding. Theme is pending owner input; use neutral accessible component defaults only.
4. Simulated communications only. Never call real SMS, email, WhatsApp, push or social APIs in this phase.
5. Django/DRF owns platform business logic and PostgreSQL persistence. FastAPI is a stateless AI processing service and never connects to the app database. Celery workers call FastAPI and persist through Django application logic. Redis is the broker.
6. Enforce organization isolation on the backend. Frontend route hiding is not authorization.
7. Keep staff and recipient experiences and authorization distinct. Staff roles are organization memberships; recipients have a global account.
8. Preserve `CampaignContent` independence from reusable templates. `CampaignTemplate` records selection only.
9. One delivery record per target/channel per distribution job; retries are child attempts. A delivery record references an audience record, a recipient, or both; at least one is required.
10. Work in small branches/tasks. Inspect before editing. Do not overwrite existing work without understanding it.
11. Add/update tests and documentation with each implementation increment.
12. At task end, report files changed, behavior implemented, tests run/results, assumptions, deviations and next dependency. Update project docs if a decision or contract changed.

## Task execution protocol
- State the exact requirement IDs being implemented.
- Summarize the intended change and affected files before broad edits.
- Implement the smallest complete vertical slice.
- Run relevant tests and lint/type checks.
- Compare implementation against the baseline docs.
- If a conflict is discovered, stop and report it; do not silently reinterpret the baseline.
