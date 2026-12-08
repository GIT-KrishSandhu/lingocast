# Milestone 3 Plan — Multi-Channel Distribution & Engagement Analytics Platform

**Project:** LingoCast — AI-Powered Multilingual Public Awareness and Mass Communication Platform  
**Status:** **Milestone 3 COMPLETE & VERIFIED** (Stage 0 + 13-Language Localization + Stage 1 + Stage 2 + Stage 3 & Stabilization + **Stage 4 Analytics Dashboards**) — **Milestone 4 Awaiting Owner Authorization**  
**Approved Stack Preserved:** React 19 + TypeScript + Material UI | Django + DRF + PostgreSQL | Celery + Redis | FastAPI AI Service (`gemini-3.8-flash` + Google Cloud NMT)

---

## 1. Milestone 3 Scope (19 Official Requirements)

1. **Multi-Channel Integration (Simulated-First Adapters):**
   - Email integration
   - SMS integration
   - WhatsApp Business API integration
   - Push notifications
   - Web Broadcast (public/portal broadcast feed)
2. **Distribution Scheduling & Execution:**
   - Campaign scheduling (`scheduled_at` / Celery ETA or beat)
   - Automated distribution via `DistributionJob`
   - Delivery tracking (`DeliveryRecord` per target + channel)
   - Failure handling and bounded automatic retries (`DeliveryAttempt`, default max 3 attempts)
3. **Engagement Monitoring & Feedback:**
   - Engagement monitoring (`EngagementEvent`: `OPEN`, `CLICK`, `RESPONSE`, `PARTICIPATION`, `VIEW`)
   - Open rates
   - Click-through rates (CTR)
   - Responses and participation
   - Recipient feedback collection (`RecipientFeedback`: `GENERAL`, `QUESTION`, `COMPLAINT`, `SUGGESTION`)
   - Positive, neutral, and negative sentiment analysis (`FeedbackAnalysis` reusing FastAPI `/analyze/sentiment-tone`)
4. **Analytics & Dashboards:**
   - Campaign performance dashboard
   - Audience engagement trends
   - Channel-wise reach
   - Language-wise analytics

---

## 2. Existing vs. Missing Architecture Mapping

| Layer | Existing Reusable Assets | New M3 Additions Required |
|---|---|---|
| **Channels & Subscriptions** | `ChannelDiscoveryShell.tsx` (UI shell), `StaffLayout`, `RecipientLayout` | Django `channels` app: unified `Channel` (publishing channels + delivery mediums), `ChannelSubscription`, `ChannelInvitation`; wire `ChannelDiscoveryShell.tsx` |
| **Distribution & Delivery** | `CampaignDeliveryRecord` (M2/M3 demo bridge), `build_campaign_delivery_context` & `render_campaign_message` (`backend/apps/campaigns/utils.py`), `portal_views.py`, Celery + Redis | Django `distributions` app: `DistributionJob`, `DeliveryRecord`, `DeliveryAttempt`, simulated channel adapter interface (`Email`, `SMS`, `WhatsApp`, `Push`, `Web Broadcast`), Celery dispatch & retry tasks |
| **Engagement & Feedback** | `RecipientDashboard.tsx`, `CommunicationsShell.tsx`, `markCommunicationRead` (`/portal/communications/<id>/read/`), FastAPI `/analyze/sentiment-tone` & `/translate` | `EngagementEvent`, `RecipientFeedback`, `FeedbackAnalysis` models; portal feedback submission + open/click/view tracking endpoints; Celery async feedback sentiment analysis calling existing FastAPI `AIServiceClient` |
| **Analytics Dashboards** | `AdminDashboard.tsx`, `ManagerDashboard.tsx`, `CampaignManagement.tsx` | Server-side analytics aggregation endpoints (`/campaigns/<id>/analytics/`, `/campaigns/<id>/engagement/`) + MUI dashboard charts/cards (performance, trends, channel reach, language breakdown) |

---

## 3. Multilingual Frontend Audit Summary (Phase 5)

- **Current Catalog (`13` languages):** `en`, `hi`, `ur` (RTL), `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`.
- **Static UI Dictionaries Implemented (`5`):** `en.ts`, `ur.ts`, `hi.ts`, `bn.ts`, `as.ts` (`121` keys each; `bn.ts:35` has `"auth.fullName": ""` empty).
- **Missing UI Dictionaries:** `8` in current catalog (`mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`); `18` if expanded to all **22 scheduled Indian languages + English** (`brx`, `doi`, `ks` [RTL], `kok`, `mai`, `mni`, `ne`, `sa`, `sat`, `sd` [RTL]).
- **Components Missing `useI18n()`:** `AdminDashboard.tsx`, `ManagerDashboard.tsx`, `AudienceManagement.tsx`, `SegmentsManagement.tsx`, `CampaignManagement.tsx`, `TeamManagement.tsx`.
- **Pre-requisite before expanding:** Owner approval of final UI language catalog (13 vs 23 languages) and whether to complete static dictionaries before or alongside M3.

---

## 4. Conditional Voice Agent Feasibility Summary (Phase 6)

- **Requirement evaluated:** Free recipient TTS voice playback across **all 22 scheduled Indian languages**.
- **Findings:**
  - **BHASHINI (ULCA/Dhruva):** Free for prototyping/non-commercial e-governance, but requires organizational onboarding/approval, enforces sandbox quotas/throttling, and has uneven TTS voice maturity for low-resource languages (`Dogri`, `Kashmiri`, `Santali`, `Bodo`).
  - **Google Cloud TTS:** Requires a billing account and lacks native support for several scheduled Indian languages (`or`, `as`, `ur`, `sa`, `sd`, `kok`, `mni`, `ne`, `brx`, `doi`, `mai`, `sat`).
  - **AI4Bharat `indic-parler-tts` (Apache 2.0):** Covers 22+ languages license-free, but requires self-hosted GPU/high-RAM compute (infeasible on free serverless tiers).
  - **Browser Web Speech API:** Free, but OS/browser-dependent and lacks consistent voices across 22 languages.
- **Recommendation:** **Exclude / defer the Voice Agent feature** from M3 because no permanently free, zero-billing-risk solution guarantees reliable coverage across all 22 scheduled Indian languages. Do not modify dashboard UI for voice unless owner approves a scoped PoC.

---

## 5. Proposed Implementation Sequence (After Owner Approval)

1. **Stage 0 — Pre-M3 Cleanups (if approved):** Protect `{{ ... }}` placeholders in `ai_service/app/services/translation/google_cloud.py`; fix `bn.ts` empty key; align `CampaignContentStudio.tsx` polling budget.
2. **Stage 1 — Unified Channels & Recipient Subscriptions:** `Channel`, `ChannelSubscription`, `ChannelInvitation` models, APIs, and `ChannelDiscoveryShell.tsx` integration.
3. **Stage 2 — Multi-Channel Distribution Engine & Retries:** `DistributionJob`, `DeliveryRecord`, `DeliveryAttempt`, simulated adapters (`Email`, `SMS`, `WhatsApp`, `Push`, `Web Broadcast`), Celery scheduling & bounded exponential retries.
4. **Stage 3 — Engagement Tracking, Feedback & AI Sentiment:** `EngagementEvent`, `RecipientFeedback`, `FeedbackAnalysis` (reusing FastAPI `/analyze/sentiment-tone`), recipient portal feedback UI.
5. **Stage 4 — Campaign Performance & Language/Channel Analytics Dashboards:** Aggregated analytics APIs and Material UI dashboards for Admins and Managers.
6. **Stage 5 — Verification & Regression:** Backend pytest, AI service pytest, Frontend Vitest + `tsc` + `vite build`, and isolated browser E2E verification.
