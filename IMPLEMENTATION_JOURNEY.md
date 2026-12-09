# LingoCast — Implementation Journey

This document preserves the chronological engineering history, architectural decisions, and milestone progression of **LingoCast** (*AI-Powered Multilingual Public Awareness and Mass Communication Platform*).

---

## Part 1 — Project Foundation

- **Objectives:** Build an institutional, multi-tenant public awareness communication platform for government departments, educational institutions, healthcare agencies, and NGOs.
- **Official Four-Milestone Structure:**
  1. **Milestone 1:** Audience Management & Campaign Planning.
  2. **Milestone 2:** AI Content Generation & Multilingual Communication Engine.
  3. **Milestone 3:** Multi-Channel Distribution & Engagement Analytics Platform.
  4. **Milestone 4:** System Integration, Testing & Project Finalization.
- **Core Architectural Decisions:**
  - **Django + DRF + PostgreSQL** owns all persistence, tenant isolation, and RBAC.
  - **Stateless FastAPI (`ai_service/`)** handles LLM and translation calls without direct PostgreSQL access.
  - **Celery + Redis** executes asynchronous AI tasks, multi-channel distributions, and feedback sentiment analysis.
  - **React 19 + TypeScript + Vite 6 + Material UI** with the approved brand palette (`#FEF3E2`, `#FFCB56`, `#73A5CA`, `#2A1A0E`) and no Tailwind CSS.

---

## Part 2 — Milestone 1: Audience Management & Campaign Planning

- **Authentication & Multi-Tenancy:**
  - Separated `StaffUser` (organization-scoped via `OrganizationMembership`: `ORG_ADMIN`, `CAMPAIGN_MANAGER`, `COMM_SPECIALIST`) from global `Recipient` accounts (`DualJWTAuthentication` + `MultiActorTokenRefreshView`).
- **Audience & Segmentation:**
  - Implemented `AudienceRecord` CRUD, CSV import with optional email-based `Recipient` linking, and `AudienceSegment` with safe `Q`-object criteria evaluation (`apps/segments/evaluator.py`).
- **Templates & Campaigns:**
  - Built `CommunicationTemplate` with whitelisted placeholders (`ALLOWED_PLACEHOLDERS` in `apps/templates/placeholders.py`) and copy-on-select semantics via `CampaignTemplate` so template edits never mutate existing `CampaignContent`.
  - Implemented campaign lifecycle (`DRAFT`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `SCHEDULED`, `RUNNING`, `COMPLETED`, `CANCELLED`).

---

## Part 3 — Milestone 2: AI Content Generation & Multilingual Communication

- **AI Content Generation:**
  - Integrated Google Gemini (`gemini-3.8-flash`, strictly preserved without silent model downgrades) via `ai_service/` for parameterized drafts (`AWARENESS`, `EMERGENCY`, `EDUCATIONAL`, `ORGANIZATIONAL`) and demographic personalization (`rural`, `urban_youth`, `elderly`).
- **Translation & Cost Controls:**
  - Integrated Google Cloud Translation v3 (Standard NMT) behind `TranslationProviderInterface` (retaining AI4Bharat IndicTrans2 compatibility) across 13 Indian languages (`en`, `hi`, `ur` RTL, `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`).
  - Added `CostGuard` (`TRANSLATION_ENABLED=false` default, daily/monthly character caps), SHA-256 caching, and in-flight deduplication.
- **Compliance, Sentiment & Two-Tier Approval:**
  - Added automated compliance checks (channel length limits, non-partisan language, emergency helpline checks), sentiment/Flesch reading ease scoring, and `PENDING_REVIEW` → `APPROVED` / `REVISION_REQUIRED` approval gates.
- **Status Note:** Core M2 workflows and live provider connectivity were verified; returning to **Milestone 2 AI functionality** remains the next active development priority before Milestone 4.

---

## Part 4 — Milestone 3 & Post-M3 Polishing

- **Unified Channel & Distribution Engine:**
  - Built `Channel` (`PUBLISHING` vs `DELIVERY_MEDIUM`), `ChannelSubscription`, `ChannelInvitation`, `DistributionJob`, `DeliveryRecord`, and `DeliveryAttempt` with bounded retries (max **3 total attempts** including initial attempt).
- **Engagement, Sentiment & Analytics:**
  - Implemented `EngagementEvent`, `RecipientFeedback`, asynchronous `FeedbackAnalysis`, and organization-scoped analytics (`/app/analytics`), plus `OrgSwitcher` automatic analytics refresh.
- **13-Language UI Localization & Urdu RTL:**
  - Completed static UI dictionaries across all 13 approved languages (`frontend/src/i18n/dictionaries/`), `dir="rtl"` support for Urdu, and global `LanguageSelector` persisted via `PATCH /api/v1/me/`.
- **Post-M3 Frontend Unslopping & Public Landing Page:**
  - Applied a 9-pass visual polish (`Unslop by Damir Sokolovsky — CC BY 4.0`) strictly preserving the 4-colour palette, corrected dashboard placeholder metrics, and built `LandingPage.tsx` at `/` with role-aware CTAs and an illustrative preview.
- **Synthetic Ecosystem Seeding:**
  - Hardened `seed_synthetic_ecosystem` for deterministic `--seed` repeatability (`3` organizations, `10` staff, `150` recipients, `7` channels, `8` campaigns including `APPROVED`, `6` templates, `420` deliveries, `636` engagement events, `45` feedback/analyses).

---

## Part 5 — Stage 3.5: Real Delivery Integrations *(Post-M3 Enhancement, Not Milestone 4)*

### Phase 1 — Real-Delivery Safety Foundation & Native Web Push
- **Safety Architecture (`backend/apps/distributions/safety.py`):**
  - Global kill switch (`REAL_DELIVERY_ENABLED=False` default), per-channel modes (`SIMULATED`, `REAL_SANDBOX`, `REAL_LIVE`), `REAL_SANDBOX` allowlists, synthetic-domain blocking (`@example.org`, etc.), fail-closed config validation, and atomic per-job send caps (`REAL_DELIVERY_MAX_PER_JOB` serialized via `DistributionJob.objects.select_for_update()`).
  - Fixed `_resolve_target_address` so `SMS` and `WHATSAPP` never fall back to email when phone is missing.
- **Native Web Push:**
  - Added `PushSubscription` (`distributions/0002_pushsubscription`), recipient-owned endpoints (`/api/v1/portal/push-subscriptions/*`), `NativeWebPushAdapter` (`pywebpush` + VAPID, returning `SENT` on push-service acceptance and deactivating `404`/`410` expired endpoints), `frontend/public/sw.js`, and localized `BrowserNotificationsCard` across all 13 languages.
  - **Verification:** Mocked backend & Vitest tests pass; live browser push verification remains pending local VAPID key setup.

### Phase 1B & Phase 3 — Gmail SMTP Integration & Controlled Verification
- **Gmail SMTP Adapter (`GmailSMTPEmailAdapter`):**
  - Uses Python stdlib `smtplib` + `ssl` (`smtp.gmail.com:587`, STARTTLS, UTF-8 plain-text), classifies auth/5xx failures as `PERMANENT` and 4xx/network timeouts as `TRANSIENT` (max 3 total attempts), and returns `DeliveryStatus.SENT` on SMTP acceptance.
- **Controlled Live Verification:**
  - Executed one-recipient `REAL_SANDBOX` verification against an explicitly allowlisted personal recipient (`DeliveryRecord` `ec6da23f-b27e-463c-a50e-c38bd4d2990c` → `DeliveryStatus.SENT` with Gmail `Message-ID`), then immediately restored `REAL_DELIVERY_ENABLED=False` and `EMAIL_DELIVERY_MODE=SIMULATED`. (`SENT` confirms SMTP acceptance; inbox placement is confirmed visually by the recipient.)

### Phase 2 — Meta WhatsApp Business Cloud API *(Implemented, Explicitly Deferred)*
- Added `WhatsAppCloudAPIAdapter`, strict E.164 normalization (`whatsapp.py`), `CampaignContent.whatsapp_template_config` (`campaigns/0006_...`), `DeliveryRecord.provider_reference` indexing (`distributions/0003_...`), and `X-Hub-Signature-256` signed webhook (`/api/v1/distributions/webhooks/whatsapp/`) with monotonic status progression (`QUEUED` → `SENT` → `DELIVERED` → `READ`) and `ReadTimeout` retry suppression to avoid duplicate sends.
- **Scope Decision (Phase 3):** Real WhatsApp delivery is **explicitly deferred** (`WHATSAPP_DELIVERY_MODE=SIMULATED`); Meta Developer account configuration is not a pending task.
- **SMS & Web Broadcast:** `SMS` remains deferred and `SIMULATED`; `Web Broadcast` remains genuine in-app portal delivery.

---

## Part 6 — Security & Operational Decisions

- **Secret Management:** All API keys, App Passwords, VAPID private keys, and webhook secrets remain in gitignored `.env` files, never logged or exposed in `DeliveryAttempt.error_message` or API responses.
- **Synthetic Data Isolation:** Synthetic `@example.org` / `.local` recipients are hard-blocked from real delivery even if misconfigured in an allowlist.
- **Consent & Ownership:** Web Push subscriptions require explicit recipient click before requesting browser permission and enforce strict `IsRecipientActor` ownership.

---

## Part 7 — Current Project State

- **Verified Complete:** M1, M2 core, M3 + analytics, Stage 4/landing polish, Stage 3.5 safety foundation, Native Web Push code, Gmail SMTP (`SENT` verified in controlled test), and deferred WhatsApp Cloud API code.
- **Pending Manual Verification:** Optional live browser test for Native Web Push (requires local VAPID keys); inbox visual confirmation for the Gmail SMTP test.
- **Known Limitations:** SMTP cannot independently verify inbox placement/opens; WhatsApp & SMS remain `SIMULATED`; Voice/TTS is excluded.

---

## Part 8 — Future Direction

1. **Immediate Priority:** Return to **Milestone 2 AI functionality** (further AI content/translation refinement and verification).
2. **Final Official Milestone:** Execute **Milestone 4 — System Integration, Testing & Project Finalization**.
3. **Deployment (Deferred):** No hosting provider is selected yet; free/low-cost hybrid deployment remains preferred while preserving container and architecture portability (accounting for Celery + Redis requirements).
