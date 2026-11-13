# Next Steps — LingoCast

## Status: Milestone 1 Completed & Verified (100%)

All Milestone 1 workstreams, models, APIs, frontend modules, and acceptance tests have been fully executed, verified against live PostgreSQL, and committed to source control.

---

## Upcoming: Milestone 2 — AI Content Generation & Multilingual Communication Engine (Weeks 3–4)

### Entry Point & Scope (per Master Context & Requirements)
Milestone 2 introduces the stateless FastAPI AI processing microservice, integrated with the existing Django core application via Celery workers and Redis broker.

### Planned Milestone 2 Execution Sequence:
1. **FastAPI AI Microservice Setup (`ai_service/`):**
   - Lightweight, stateless FastAPI service architecture.
   - Internal service token authentication between Django/Celery and FastAPI.
   - Mock LLM / Gemini API client integration layer.
2. **AI Task Queue & Worker Pipeline (Django + Celery + Redis):**
   - Django `AITask` lifecycle model (`QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`).
   - Celery async worker calling FastAPI endpoints and persisting results back to Django `CampaignContent`.
   - Polling endpoint `/api/v1/ai-tasks/<id>/status/` with frontend progress display.
3. **Multilingual Generation & Indian Language Translation:**
   - Multi-channel content generation (Email, SMS, WhatsApp, Web, Push).
   - Translation engine targeting major Indian languages (Hindi, Tamil, Telugu, Bengali, Marathi, etc.).
   - Tone, urgency, and audience-demographic adaptation (e.g. simplified phrasing for specific age/education segments).
4. **Content Validation, Sentiment Analysis & Safety Filters:**
   - Pre-dispatch automated content validation (length checks per channel, character encodings, prohibited keywords, sentiment analysis).
5. **Campaign Content Review UI:**
   - Communication Specialist & Campaign Manager UI for inspecting, regenerating, and manually tweaking multilingual AI variants before final campaign approval.

### Prerequisites for Milestone 2 Kickoff:
- Project owner sign-off on the Milestone 1 Acceptance Report.
- Confirmation of Redis container activation in Docker Compose.
- Selection/configuration of LLM API key / provider (e.g. Google Gemini API free/developer tier).
