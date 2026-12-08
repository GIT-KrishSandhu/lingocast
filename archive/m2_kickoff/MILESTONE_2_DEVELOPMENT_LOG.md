# Milestone 2 Development Log — LingoCast

**Official milestone:** AI Content Generation & Multilingual Communication Engine  
**Current priority:** Complete M2 AI functionality. Deployment is deferred.  
**Budget principle:** Prefer free/low-cost services; no paid infrastructure without explicit owner approval.

> This log consolidates the latest handoff information. Task 01 and Task 02 completion details below are based on Antigravity implementation reports reviewed in the project conversation. They have not been independently re-audited in this document. Reinspect the repository before relying on exact file paths or behavior.

## Approved AI decisions
- Gemini API, selected model `gemini-3.8-flash` (verify availability; no silent substitution).
- Google Cloud Translation Standard NMT.
- Google Cloud project `lingocast-516015`.
- Provider-independent `TranslationProviderInterface`.
- Initial language codes: `en`, `hi`, `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`.
- Secrets are environment-only and must never be committed, pasted into prompts or logged.

## Task 01: AI Processing Service Foundation, Gemini Integration & IndicTrans2 Feasibility
**Status:** Reported COMPLETED & VERIFIED  
**Date in prior report:** 2026-11-26

Reported scope/results:
- FastAPI stateless AI microservice under `ai_service/`.
- Gemini client integration, structured generation endpoint and bounded retry/timeout handling.
- Internal service authentication.
- Translation interface, request/response contracts, mock provider, IndicTrans2 adapter/stub and 12-language catalog.
- Docker Compose Redis and AI service additions.
- IndicTrans2 feasibility research.
- 17 AI-service tests reported passing; 37 backend and 41 frontend tests reported passing; frontend typecheck/build reported clean.

Caveats:
- Live Gemini call was not tested because the owner had not configured `GEMINI_API_KEY`.
- IndicTrans2 weights were not installed; no local inference availability should be assumed.

## Task 02: Google Cloud Translation Provider & Cost Protection
**Status:** Reported COMPLETED & VERIFIED

Reported scope/results:
- Google Cloud Translation v3 SDK provider using NMT.
- `CostGuard`, translation cache and in-flight deduplication.
- Configurable enablement/provider and limits for request length, daily/monthly characters and target language count.
- Tests mocked Google API; 36 AI-service, 37 backend and 41 frontend tests reported passing.

Caveats:
- Real Google service-account authentication and a live translation request were not verified.
- Credentials remain the owner's responsibility and must be configured securely outside Git.
- Reported guard/cache/deduplication state is in-memory (Python dictionaries/locks). This is not a shared, atomic solution across multiple workers/instances. Revisit before distributed production operation; do not expand this into deployment work now unless required by current M2 acceptance.
- Exact environment variables and limits must be verified against repository files before reuse.

## Task 03: Django AITask + Celery Worker Pipeline Integration
**Status:** NEXT — not yet reported complete

Planned implementation:
- Django-owned `AITask` lifecycle and APIs.
- Enqueue through existing Celery + Redis.
- Worker calls existing FastAPI generation/translation endpoints using internal service auth.
- Persist successful results to the appropriate campaign-specific content.
- Polling status endpoint.
- Bounded transient-only retries and idempotent execution/result persistence.
- Preserve tenant and role permissions and campaign content snapshot semantics.

Acceptance must include lifecycle, permissions, success/failure, retry, duplicate-execution and persistence tests. Keep FastAPI stateless and keep deployment out of scope.

## Milestone 2 official scope still to address
Based on the official project requirements:
- LLM-based campaign content, announcements, alerts and awareness message generation.
- Multilingual translation for major Indian languages.
- Audience-specific personalization using recipient profiles and communication objectives.
- Sentiment-aware content/tone optimization.
- AI-powered content quality review and compliance validation before communication deployment.
- FastAPI services for generation, translation and personalization workflows.

Do not treat the above list as permission to invent new product features or change the UI theme. Break work into owner-approved, repository-grounded tasks.

## Verification discipline
For every task, record exact test commands and results. Distinguish mocked provider tests from live provider tests. Never claim a live Gemini/Google Translation call was tested unless it actually was.
