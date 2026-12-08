# ANTIGRAVITY KICKOFF PROMPT — LINGOCAST MILESTONE 2, TASK 03
## Django AITask + Celery Worker Pipeline Integration

You are continuing an existing LingoCast codebase. This is NOT a greenfield project and NOT permission to redesign the architecture.

## 0. Mandatory context recovery — do this first
Before editing anything:

1. Inspect the actual repository tree, Git status, current branch and recent commits.
2. Read these project files in full if present:
   - `PROJECT_CONTEXT.md`
   - `DECISION_REGISTER.md`
   - `IMPLEMENTATION_STATUS.md`
   - `NEXT_STEPS.md`
   - `MILESTONE_2_DEVELOPMENT_LOG.md`
3. Inspect the existing Django, FastAPI (`ai_service/`), Celery, Redis, Docker Compose, campaign-content and authentication implementations.
4. Verify which parts of M2 Task 01 and Task 02 actually exist in the repository. The handoff says they were reported complete, but you must verify actual code, configuration and tests rather than trusting prior prompt history.
5. Identify existing APIs, models, serializers, task functions, service clients and tests. Reuse them. Do not recreate or duplicate existing functionality.
6. If the repository conflicts with the context files, stop and report the discrepancy before making a material architectural change. Do not silently choose one version.

Do not assume you remember previous Antigravity sessions. The repository and these files are the continuity source of truth.

## 1. Project identity and fixed constraints
- Product brand: LingoCast.
- Official academic project title: AI-Powered Multilingual Public Awareness and Mass Communication Platform.
- Exactly four official milestones. Current milestone is Milestone 2: AI Content Generation & Multilingual Communication Engine.
- Milestone 1 is complete; preserve it.
- Frontend: React 19, TypeScript, Vite 6, Material UI only. Preserve existing palette, theme, assets and UI patterns.
- Main backend: Django 6.1 + DRF + Simple JWT.
- PostgreSQL is owned exclusively by Django.
- AI microservice: stateless FastAPI in `ai_service/`; it must not access PostgreSQL directly.
- Async: existing Celery + Redis setup.
- Local development: Docker Compose.
- Tenant isolation, role permissions, staff/recipient separation and campaign assignment restrictions are mandatory.
- `CampaignContent` is an independent snapshot; do not add a source-template FK or make existing campaign content change when reusable templates are edited.
- No unrequested features, unrelated refactors, redesigns, deployment work or Milestone 3 distribution functionality.

## 2. Approved AI provider configuration
- Generation provider: Google Gemini API.
- Selected model: `gemini-3.8-flash`. Verify actual model availability and API compatibility; do not silently substitute another model.
- Secret variable: `GEMINI_API_KEY`. Owner configures it locally in `ai_service/.env`; do not ask for it or expose it.
- Translation provider: Google Cloud Translation Standard NMT.
- Google Cloud project ID: `lingocast-516015`.
- Translation API and service account are reported as configured by the owner. Private credentials must remain outside Git and must never appear in logs, prompts or source files.
- Translation provider abstraction `TranslationProviderInterface` must remain provider-independent.
- Initial language codes: `en`, `hi`, `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`.
- Task 02 reported Google Cloud provider, cost guard, cache and in-flight deduplication. Tests mocked the Google API; do not claim live connectivity.

## 3. Approved async task architecture
Implement the existing approved architecture, not a replacement:

1. Django authenticates/authorizes the requesting staff user and validates access to the relevant organization, campaign and campaign content.
2. Django creates an `AITask` record BEFORE enqueueing work.
3. Django enqueues the task using existing Celery + Redis.
4. Celery worker updates task state to `PROCESSING` and invokes the relevant existing FastAPI endpoint over internal HTTP.
5. Worker authenticates using the existing internal service authentication mechanism.
6. FastAPI performs AI processing and returns structured data. FastAPI remains stateless and never writes to PostgreSQL.
7. Django-side logic persists the successful result to the correct campaign-specific `CampaignContent`.
8. Client polls the task status endpoint and receives a terminal `COMPLETED` or `FAILED` state.

Task statuses:
- `QUEUED`
- `PROCESSING`
- `COMPLETED`
- `FAILED`

Retry metadata must be stored separately from the main lifecycle status. Automatic retries are permitted only for temporary/transient errors and must have a bounded maximum. Duplicate execution and duplicate result persistence must be protected through idempotency.

## 4. Exact task scope
Implement and test the Django/Celery orchestration layer required to connect the existing services:

### A. Repository-grounded model and lifecycle
- Inspect whether `AITask` or equivalent already exists.
- If absent, implement the smallest model consistent with the approved lifecycle and current Django conventions.
- Store only fields justified by actual workflow needs (for example task UUID, organization/requester, campaign/content relation where appropriate, operation type, status, input reference/snapshot as appropriate, result/error metadata, retry metadata, timestamps and idempotency key).
- Do not duplicate campaign content or introduce a second source of truth.
- Add indexes/constraints where justified.
- Use migrations and preserve existing data.

### B. API and authorization
- Add or complete the authenticated task-creation API and status polling API using existing `/api/v1/` conventions.
- Expected polling route from the handoff is `/api/v1/ai-tasks/<id>/status/`; if an established route already exists, preserve it and document the actual route rather than creating a duplicate.
- Enforce organization isolation on reads and writes.
- Enforce existing persona boundaries: Communication Specialists can only work on campaigns assigned to them; Campaign Managers follow existing campaign permissions; Organization Administrators retain their approved authority.
- Reject recipient tokens from staff-only AI task operations.
- Validate request payloads and ownership server-side; never trust organization IDs or role claims supplied by the client without resolving them through authenticated server-side context.

### C. Celery execution and FastAPI client
- Reuse current Celery configuration and Redis broker.
- Reuse existing FastAPI endpoints and internal service authentication.
- Implement robust HTTP timeouts and bounded retry behavior.
- Classify transient errors (e.g. temporary network/service failures or rate limits) separately from permanent validation/authentication errors.
- Never retry permanent errors indefinitely.
- Never log API keys, service tokens, credential JSON, full secret-bearing headers or sensitive personal data.
- Ensure worker exceptions result in a useful, sanitized failure state and do not leave tasks stuck in `PROCESSING`.
- Avoid adding new infrastructure, broker products or provider dependencies.

### D. Idempotency and persistence
- Protect against duplicate Celery delivery and repeated task execution.
- Ensure a task cannot create duplicate campaign content variants on retry.
- Persist results through Django ORM/service layer only.
- Preserve the independent `CampaignContent` snapshot rule and existing campaign/template behavior.
- Ensure task status and result persistence are transactionally consistent as far as the current architecture allows.
- Do not let a late retry overwrite a newer user edit or a result belonging to a different task/content record.

### E. Polling contract
- Return stable, documented task fields and status values.
- Do not expose internal stack traces, provider credentials or raw secret-bearing error messages.
- Ensure terminal states stop further polling.
- Keep the frontend contract clear. Do not build or redesign a progress UI in this task unless the repository already requires a minimal API-contract adjustment; the UI can be a separate scoped task.

## 5. Explicit non-goals
Do NOT:
- Work on deployment, hosting providers, Vercel, Render, Cloud Run, Neon production setup or production secrets.
- Choose or implement a hosting topology.
- Add platform-specific deployment adapters.
- Rebuild the FastAPI service or translation provider from scratch.
- Add new AI providers or silently change the selected Gemini model.
- Implement Milestone 3 channels, message dispatch, scheduling or engagement analytics.
- Add unapproved UI screens, themes, palettes or navigation.
- Implement broad sentiment/compliance features unless a minimal existing contract is already part of this exact task.
- Refactor unrelated M1 code.
- Paste, request, print or commit credentials.

## 6. Deployment-portability requirement (not deployment implementation)
Keep this task portable:
- Use environment-based configuration already established by the project.
- Avoid hardcoded hostnames, Vercel-specific APIs or cloud-vendor assumptions.
- Keep FastAPI stateless.
- Keep Celery task code independent of a specific hosting provider.
- Preserve Docker Compose local development.
- Do not overengineer for hypothetical future deployment.

## 7. Testing and acceptance criteria
Add/update tests proving at minimum:

1. Authorized user can create a task for an allowed campaign/content item.
2. Unauthorized role, recipient token, unassigned specialist or cross-tenant user cannot create/read another organization's task.
3. Task record exists before enqueue; enqueue failure is handled consistently and does not leave a misleading queued task.
4. Valid task transitions through `QUEUED` → `PROCESSING` → `COMPLETED`.
5. FastAPI success response is persisted to the correct campaign content through Django.
6. Temporary failure triggers only bounded retry behavior.
7. Permanent validation/authentication failure does not retry.
8. Exhausted retries result in `FAILED` with sanitized error details.
9. Duplicate Celery execution does not duplicate campaign content or corrupt terminal status.
10. Status polling returns correct state and hides internal secrets/stack traces.
11. Existing M1 campaign content/template snapshot behavior remains intact.
12. FastAPI tests still prove it has no direct database dependency.

Use mocked FastAPI/Gemini/Google endpoints in automated tests. Do not make live paid/provider calls in tests. Clearly state that mocked tests do not prove live provider connectivity.

Run:
- AI service test suite.
- Django backend test suite.
- Frontend tests if contracts/types changed.
- TypeScript typecheck and production build if frontend files changed.
- Relevant migration checks and Docker Compose/service health checks where available.

Report exact commands and actual pass/fail counts. Do not copy historical test counts as current results.

## 8. Documentation and handoff updates
After implementation, update these files consistently:
- `PROJECT_CONTEXT.md`
- `DECISION_REGISTER.md` (only if a genuinely new owner-approved decision is made)
- `IMPLEMENTATION_STATUS.md`
- `NEXT_STEPS.md`
- `MILESTONE_2_DEVELOPMENT_LOG.md`

Record:
- Actual files created/modified.
- Actual model/API/task contracts.
- Migrations.
- Retry/idempotency behavior.
- Tests and exact results.
- Mocked versus live integration status.
- Known limitations/blockers.
- The single recommended next task.

Do not claim a file was updated if it was not.

## 9. Required final report
Return a concise but complete report with:
1. Repository state and context files read.
2. Existing functionality discovered before changes.
3. Implementation summary.
4. Exact files created/modified.
5. API and task lifecycle contracts.
6. Security/tenant/role enforcement.
7. Retry and idempotency behavior.
8. Migrations and commands run.
9. Test results with exact counts.
10. Mocked/live provider verification distinction.
11. Any deviations or blockers requiring owner decisions.
12. Updated documentation confirmation.
13. One recommended next task, without starting it.

## 10. Stop conditions
Stop and ask the project owner before proceeding if:
- Existing code materially conflicts with approved architecture.
- A change would require a new provider, paid service, new infrastructure or hosting decision.
- Required API contracts cannot be implemented without changing an owner-approved decision.
- Existing campaign-content schema cannot safely support the required persistence without a design decision.
- You discover a security or data-integrity risk requiring broader changes.

**Start with repository inspection and context recovery. Then implement only Task 03. Do not start any later task without approval.**
