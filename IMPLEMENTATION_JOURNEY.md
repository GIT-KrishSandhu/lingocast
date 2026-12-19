# LingoCast — Implementation Journey

This document preserves the chronological engineering history and architectural decisions of **LingoCast** (*AI-Powered Multilingual Public Awareness and Mass Communication Platform*).

---

## Part 1 — Project Foundation

- **Objectives:** Build an institutional, multi-tenant public awareness communication platform for government departments, educational institutions, healthcare agencies, and NGOs.
- **Core Architectural Decisions:**
  - **Django + DRF + PostgreSQL** owns all persistence, tenant isolation, and RBAC.
  - **Stateless FastAPI (`ai_service/`)** handles LLM and translation calls without direct PostgreSQL access.
  - **Celery + Redis** executes asynchronous AI tasks, multi-channel distributions, and feedback sentiment analysis.
  - **React 19 + TypeScript + Vite 6 + Material UI** with the approved brand palette (`#FEF3E2`, `#FFCB56`, `#73A5CA`, `#2A1A0E`) and no Tailwind CSS.

---

## Part 2 — Audience Management, Multi-Tenancy & Campaign Planning

- **Authentication & Multi-Tenancy:**
  - Separated `StaffUser` (organization-scoped via `OrganizationMembership`: `ORG_ADMIN`, `CAMPAIGN_MANAGER`, `COMMUNICATION_SPECIALIST`) from global `Recipient` accounts (`DualJWTAuthentication` + `MultiActorTokenRefreshView`).
- **Audience & Segmentation:**
  - Implemented `AudienceRecord` CRUD, CSV import with optional email-based `Recipient` linking, and `AudienceSegment` with safe `Q`-object criteria evaluation (`apps/segments/evaluator.py`).
- **Templates & Campaigns:**
  - Built `CommunicationTemplate` with whitelisted placeholders (`ALLOWED_PLACEHOLDERS` in `apps/templates/placeholders.py`) and copy-on-select semantics via `CampaignTemplate` so template edits never mutate existing `CampaignContent`.
  - Implemented campaign lifecycle (`DRAFT`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `SCHEDULED`, `RUNNING`, `COMPLETED`, `CANCELLED`).

---

## Part 3 — AI Content Generation & Multilingual Communication

- **AI Content Generation:**
  - Integrated Google Gemini via `ai_service/` for parameterized drafts (`AWARENESS`, `EMERGENCY`, `EDUCATIONAL`, `ORGANIZATIONAL`) and demographic personalization (`rural`, `urban_youth`, `elderly`).
- **Translation & Cost Controls:**
  - Integrated Google Cloud Translation v3 (Standard NMT) behind `TranslationProviderInterface` (retaining AI4Bharat IndicTrans2 compatibility) across 13 Indian languages (`en`, `hi`, `ur` RTL, `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`) with `{{ placeholder }}` token protection.
  - Added `CostGuard` (`TRANSLATION_ENABLED=false` default, daily/monthly character caps), SHA-256 caching, and in-flight deduplication.
- **Compliance, Sentiment & Two-Tier Approval:**
  - Added automated compliance checks (channel length limits, non-partisan language, emergency helpline checks), sentiment/Flesch reading ease scoring, and `PENDING_REVIEW` → `APPROVED` / `REVISION_REQUIRED` approval gates.

---

## Part 4 — Multi-Channel Distribution, Analytics & UI Localization

- **Unified Channel & Distribution Engine:**
  - Built `Channel` (`PUBLISHING` vs `DELIVERY_MEDIUM`), `ChannelSubscription`, `ChannelInvitation`, `DistributionJob`, `DeliveryRecord`, and `DeliveryAttempt` with bounded retries (max **3 total attempts** including initial attempt).
- **Engagement, Sentiment & Analytics:**
  - Implemented `EngagementEvent`, `RecipientFeedback`, asynchronous `FeedbackAnalysis`, and organization-scoped analytics (`/app/analytics`), plus `OrgSwitcher` automatic analytics refresh.
- **13-Language UI Localization & Urdu RTL:**
  - Completed static UI dictionaries across all 13 approved languages (`frontend/src/i18n/dictionaries/`), `dir="rtl"` support for Urdu, and global `LanguageSelector` persisted via `PATCH /api/v1/me/`.
- **Frontend Visual Refinement & Public Landing Page:**
  - Applied a 9-pass visual polish preserving the 4-colour palette, corrected dashboard placeholder metrics, built `LandingPage.tsx` at `/` with role-aware CTAs, and upgraded `AuthLayout.tsx` with a responsive two-column civic-warm split layout, ambient animated graphics, and complete 13-language localization across `/login` and `/register`.
- **Synthetic Ecosystem Seeding:**
  - Hardened `seed_synthetic_ecosystem` for deterministic `--seed` repeatability (`3` organizations, `10` staff, `150` recipients, `7` channels, `8` campaigns including `APPROVED`, `6` templates, `420` deliveries, `636` engagement events, `45` feedback/analyses).

---

## Part 5 — Real Delivery Channel Integrations

### Real-Delivery Safety Foundation & Native Web Push
- **Safety Architecture (`backend/apps/distributions/safety.py`):**
  - Global kill switch (`REAL_DELIVERY_ENABLED=False` default), per-channel modes (`SIMULATED`, `REAL_SANDBOX`, `REAL_LIVE`), `REAL_SANDBOX` allowlists, synthetic-domain blocking (`@example.org`, `.local`), fail-closed config validation, and atomic per-job send caps (`REAL_DELIVERY_MAX_PER_JOB` serialized via `DistributionJob.objects.select_for_update()`).
  - Fixed `_resolve_target_address` so `SMS` and `WHATSAPP` never fall back to email when phone is missing.
- **Native Web Push:**
  - Added `PushSubscription` (`distributions/0002_pushsubscription`), recipient-owned endpoints (`/api/v1/portal/push-subscriptions/*`), `NativeWebPushAdapter` (`pywebpush` + VAPID, returning `SENT` on push-service acceptance and deactivating `404`/`410` expired endpoints), `frontend/public/sw.js`, and localized `BrowserNotificationsCard` across all 13 languages.
  - **Verification:** Mocked backend & Vitest tests pass; live browser push verification remains pending local VAPID key setup.

### Gmail SMTP Integration & Live Verification
- **Gmail SMTP Adapter (`GmailSMTPEmailAdapter`):**
  - Uses Python stdlib `smtplib` + `ssl` (`smtp.gmail.com:587`, STARTTLS, UTF-8 plain-text), classifies auth/5xx failures as `PERMANENT` and 4xx/network timeouts as `TRANSIENT` (max 3 total attempts), and returns `DeliveryStatus.SENT` on SMTP acceptance.
- **Live Verification:**
  - Verified controlled `REAL_SANDBOX` delivery to an allowlisted personal recipient (`DeliveryStatus.SENT` with Gmail `Message-ID` and confirmed inbox receipt).

### Meta WhatsApp Business Cloud API *(Implemented, Explicitly Deferred)*
- Added `WhatsAppCloudAPIAdapter`, strict E.164 normalization (`whatsapp.py`), `CampaignContent.whatsapp_template_config` (`campaigns/0006_...`), `DeliveryRecord.provider_reference` indexing (`distributions/0003_...`), and `X-Hub-Signature-256` signed webhook (`/api/v1/distributions/webhooks/whatsapp/`) with monotonic status progression (`QUEUED` → `SENT` → `DELIVERED` → `READ`) and `ReadTimeout` retry suppression to avoid duplicate sends.
- **Scope Decision:** Real WhatsApp delivery is **explicitly deferred** (`WHATSAPP_DELIVERY_MODE=SIMULATED`); Meta Developer account configuration is not a pending task.
- **SMS & Web Broadcast:** `SMS` remains deferred and `SIMULATED`; `Web Broadcast` remains genuine in-app portal delivery.

---

## Part 6 — Inter-Role Workflows, AI Resilience & Production Polish

- **Inter-Role Campaign Assignment & Variant Editing:**
  - Added `GET /api/v1/campaigns/assignable-staff/` (`ORG_ADMIN` and `CAMPAIGN_MANAGER`) and fixed `CampaignManagement.tsx` to assign using `OrganizationMembership.id` (`membership_id`) instead of `staff_user.id`, resolving cross-role specialist assignment.
  - Added an **Edit** modal in `CampaignContentStudio.tsx` backed by `PATCH /api/v1/campaigns/{id}/contents/{content_id}/` for editing generated multilingual subjects and bodies with LTR/RTL support.
- **AI Resilience, Fallback & Placeholder Injection:**
  - Configured `GEMINI_FALLBACK_MODELS` (`gemini-3.5-flash, gemini-3.6-flash, gemini-3.7-flash, gemini-3.8-flash, gemini-3.1-flash-lite`) for immediate failover on `503`/`504`/`429`/`404`, fast-fail `401`/`429` handling, and deterministic `check X/N` polling progress.
  - Fixed f-string escaping in `PromptTemplateEngine.build_prompt()` so Gemini emits literal `{{...}}` placeholders, added single-brace normalization in `render_campaign_message()`, raised `max_output_tokens` to `>=2048`, and added `_extract_subject_and_body()` for truncated JSON recovery.
- **Distribution Job Completion Tracking & UI Polish:**
  - Updated `DistributionJob.refresh_counters()` so `SENT` records (such as Gmail SMTP) transition jobs to `COMPLETED` / `PARTIALLY_FAILED` and display `sent_count` in the distribution table.
  - Pruned internal tech-stack, demo, and simulated labels across UI components and all 13 language dictionaries.

---

## Part 7 — Security & Operational Decisions

- **Secret Management:** All API keys, App Passwords, VAPID private keys, and webhook secrets remain in gitignored `.env` files, never logged or exposed in `DeliveryAttempt.error_message` or API responses.
- **Synthetic Data Isolation:** Synthetic `@example.org` / `.local` recipients are hard-blocked from real delivery even if misconfigured in an allowlist.
- **Consent & Ownership:** Web Push subscriptions require explicit recipient click before requesting browser permission and enforce strict `IsRecipientActor` ownership.

---

## Part 8 — Current State & Future Direction

- **Known Limitations:** SMTP cannot independently verify inbox placement/opens; WhatsApp & SMS remain `SIMULATED`; Voice/TTS is excluded.
- **Deployment (Deferred):** No hosting provider is selected yet; free/low-cost hybrid deployment remains preferred while preserving container and architecture portability (accounting for Celery + Redis requirements).
