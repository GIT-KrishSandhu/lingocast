# Next Steps — LingoCast

## Current status
- Milestone 1: reported complete.
- Milestone 2: active.
- M2 Task 01: reported complete.
- M2 Task 02: reported complete.
- Next: **M2 Task 03 — Django AITask + Celery Worker Pipeline Integration**.
- Deployment: deferred; do not work on it during this task.

## Task 03 objective
Connect the existing Django core, Celery/Redis and stateless FastAPI AI service into the approved asynchronous task lifecycle.

### Required workflow
1. Authenticated/authorized client requests an AI operation through Django.
2. Django validates campaign/content permissions and creates an `AITask` record before enqueueing.
3. Django enqueues the task using the existing Celery/Redis setup.
4. Worker marks task `PROCESSING` and calls the appropriate FastAPI endpoint using existing internal service authentication.
5. Worker handles transient/permanent failures distinctly; automatic retries are bounded and transient-only.
6. On success, Django-side logic persists the result to the correct campaign-specific `CampaignContent` record without changing template snapshot semantics.
7. Client polls `/api/v1/ai-tasks/<id>/status/` (or preserve the repository's established route if it already exists).
8. Task reaches `COMPLETED` or `FAILED`; retry metadata is separate from the main lifecycle status.

### Task 03 guardrails
- Inspect actual repository and existing Task 01/02 code first; do not recreate existing modules.
- Preserve tenant isolation, RBAC, campaign assignment permissions and staff/recipient separation.
- FastAPI remains stateless and must not connect directly to PostgreSQL.
- Django remains the sole owner of application persistence and `AITask`.
- Use existing Celery/Redis configuration where possible; do not add a new queue platform.
- Use existing internal service authentication; never log tokens or secrets.
- Protect against duplicate execution and repeated result persistence.
- Retry only temporary errors, with a bounded count and appropriate backoff.
- Do not overwrite or mutate reusable templates. `CampaignContent` remains an independent snapshot.
- Do not add production hosting/deployment work.
- Do not implement Milestone 3 distribution or unrelated UI redesign.

## After Task 03
Antigravity must report what was implemented, exact changed files, tests and commands/results, any mocked/live API limitations, remaining issues and the single recommended next task. Update `PROJECT_CONTEXT.md`, `DECISION_REGISTER.md`, `IMPLEMENTATION_STATUS.md`, `NEXT_STEPS.md` and `MILESTONE_2_DEVELOPMENT_LOG.md` consistently.

The next M2 task after Task 03 must be proposed from the official M2 scope and current repository state; do not assume or start it without the owner's approval.
