# Milestone 3 Changelog — LingoCast

## [Standalone Synthetic Data Reset & Generation Exercise] — 2026-12-08
- Created `backend/apps/core/management/commands/seed_synthetic_ecosystem.py` (deterministic `--seed 42`, local-DB guarded `--reset --confirm-reset`, env-based password via `LINGOCAST_SYNTHETIC_PASSWORD`).
- Backed up `lingocast_db` via `pg_dump` before clearing operational demo rows while preserving the 5 platform `DELIVERY_MEDIUM` channels and Django schema/migrations.
- Seeded `3` organizations, `10` staff accounts, `150` recipients (all 3 demographics & 13 languages), `365` audience records, `7` publishing channels (`6` public, `1` private), `261` subscriptions, `3` templates, `7` campaigns, `40` contents, `5` distribution jobs, `420` deliveries, `478` attempts, `636` engagement events, `45` feedback items, and `45` synthetic sentiment analyses.
- Verified **172/172** automated tests (`70` Django + `42` AI service + `60` Vitest), `makemigrations --check`, `tsc && vite build`, and isolated browser E2E across multi-org staff analytics and Urdu RTL/unsubscribed recipient portals.

## [Stage 3 Stabilization + Stage 4 Campaign Performance & Analytics Dashboards] — 2026-12-08
### Stage 3 Stabilization
- Extended `GET /api/v1/portal/communications/` in `backend/apps/campaigns/portal_views.py` to return `is_acknowledged` derived from persisted `PARTICIPATION` `EngagementEvent`s per authenticated recipient.
- Updated `frontend/src/api/portal.ts` and `frontend/src/features/recipient-portal/CommunicationsShell.tsx` to initialize persisted acknowledgement state on load and apply logical CSS icon spacing (`marginInlineEnd`/`marginInlineStart`) for Urdu RTL buttons.

### Stage 4 Analytics Backend & Frontend
- Implemented database-aggregated analytics engine in `backend/apps/engagement/analytics.py` (`parse_analytics_date_range`, `build_analytics_payload`) with explicit denominators, unique open/click rates, daily engagement trends, channel-wise reach, language-wise analytics, and completed-vs-pending/skipped/failed sentiment separation.
- Exposed `GET /api/v1/engagement/analytics/` and `GET /api/v1/campaigns/<campaign_id>/analytics/` under `IsCommunicationSpecialist` tenant isolation.
- Created `frontend/src/api/analytics.ts` and `frontend/src/features/analytics/AnalyticsDashboard.tsx` using Material UI and Recharts (`LineChart`, `BarChart`, `PieChart`), wired into `StaffLayout.tsx` and `router.tsx` (`/app/analytics`), and added `nav.analytics` + `analytics.*` keys across all 13 language dictionaries.
- Verified **172/172** automated tests (`70` Django + `42` AI service + `60` Vitest), `makemigrations --check`, `tsc && vite build`, and isolated browser E2E for Stage 3 stabilization and Stage 4 Analytics (including Urdu RTL).

## [Stage 3 — Engagement Tracking, Recipient Feedback & AI Sentiment Analysis] — 2026-12-08
### Backend & Celery
- Created `backend/apps/engagement/` (`EngagementEvent`, `RecipientFeedback`, `FeedbackAnalysis`, `0001_initial` migration) supporting `OPEN`/`CLICK`/`RESPONSE`/`PARTICIPATION`/`VIEW` events and `GENERAL`/`QUESTION`/`COMPLAINT`/`SUGGESTION` feedback.
- Implemented `analyze_feedback_sentiment` Celery task in `backend/apps/engagement/tasks.py` calling existing stateless FastAPI `POST /api/v1/analyze/sentiment-tone` via `AIServiceClient` without PII, with content-hash deduplication and bounded transient retries.
- Exposed `/api/v1/portal/engagement/`, `/api/v1/portal/feedback/`, `/api/v1/campaigns/<id>/feedback/`, `/api/v1/campaigns/<id>/engagement/`, and `/api/v1/engagement/feedback/<id>/analyze/` with strict recipient ownership, RBAC, and tenant isolation; unified `markCommunicationRead` with idempotent `OPEN` events.

### Frontend & Verification
- Updated `frontend/src/api/portal.ts` and `frontend/src/features/recipient-portal/CommunicationsShell.tsx` with Acknowledge (`PARTICIPATION`) action, localized Feedback submission dialog, and async Sentiment status display across all 13 UI dictionaries.
- Verified **165/165** automated tests (`68` Django + `42` AI service + `55` Vitest), `makemigrations --check`, `tsc && vite build`, and isolated browser E2E (`POST /portal/engagement/` `201`, `POST /portal/feedback/` `201`, `Sentiment: Analyzing` -> `Sentiment: Positive`, Urdu RTL). Stage 4 has **not** started.

## [Stage 2 — Multi-Channel Distribution Engine & Delivery Tracking] — 2026-12-08
### Backend & Celery
- Created `backend/apps/distributions/` (`DistributionJob`, `DeliveryRecord`, `DeliveryAttempt`, `0001_initial` migration).
- Implemented 5 modular simulated adapters (`SimulatedEmailAdapter`, `SimulatedSMSAdapter`, `SimulatedWhatsAppAdapter`, `SimulatedPushAdapter`, `SimulatedWebBroadcastAdapter`) in `backend/apps/distributions/adapters.py`.
- Implemented Celery fan-out (`execute_distribution_job`), per-record delivery with bounded exponential retries (`deliver_single_record`, max 3 attempts, idempotent `DeliveryAttempt`), and `dispatch_due_scheduled_jobs`.
- Exposed `/api/v1/campaigns/<id>/distributions/` and `/api/v1/distributions/{,<id>/,<id>/deliveries/,<id>/deliveries/<did>/attempts/,<id>/cancel/,<id>/reschedule/}` with strict RBAC and tenant isolation.
- Integrated Stage 2 `WEB_BROADCAST` / `PUBLISHING` `DeliveryRecord`s into `/api/v1/portal/communications/` and `/read/`.

### Frontend & Verification
- Added `frontend/src/api/distributions.ts`, `CampaignDistributionDialog.tsx`, and `dist.*` keys across all 13 UI language dictionaries.
- Wired **Distribute Campaign** button in `CampaignManagement.tsx` (restricted to `ORG_ADMIN` and `CAMPAIGN_MANAGER`).
- Verified **159/159** automated tests (`65` Django + `42` AI service + `52` Vitest), `makemigrations --check`, `tsc && vite build`, and isolated browser E2E (`COMPLETED` job, 6 deliveries, `sim-web_broadcast-*` attempt, Urdu RTL, and Recipient Web Broadcast visibility). Stage 3 has **not** started.

## [Stage 0 + 13-Language Localization + Stage 1 Channel Infrastructure] — 2026-12-08
### Documentation Archival
- Moved `infosys_antigravity_handoff/` → `archive/m1_handoff_v1/` and `LingoCast_Milestone_2_Kickoff_and_Handoff/` → `archive/m2_kickoff/` (preserving `infosys_antigravity_handoff 2/` and all root continuity docs).

### Stage 0 Stabilization
- Added `<span translate="no">` placeholder masking and restoration in `ai_service/app/services/translation/google_cloud.py` + regression test in `ai_service/tests/test_google_translation.py`.
- Realigned `frontend/src/i18n/dictionaries/bn.ts` (`auth.fullName` and subsequent keys, zero empty values).
- Aligned `CampaignContentStudio.tsx` polling to 3s initial interval with 1.5x exponential backoff capped at 15s (5-min max budget) + task deduplication and close/unmount cleanup.

### Complete 13-Language Frontend Localization
- Added `mr.ts`, `te.ts`, `ta.ts`, `kn.ts`, `ml.ts`, `gu.ts`, `pa.ts`, `or.ts` and registered all 13 dictionaries (`221` keys each, `0` missing, `0` empty) in `frontend/src/i18n/index.tsx`.
- Wired `useI18n()` into `AdminDashboard.tsx`, `ManagerDashboard.tsx`, `AudienceManagement.tsx`, `SegmentsManagement.tsx`, `CampaignManagement.tsx`, `TeamManagement.tsx`, `ChannelDiscoveryShell.tsx`, and `LoginForm.tsx` submit button.

### Stage 1 Channel Infrastructure
- Created `backend/apps/channels/` (`Channel`, `ChannelSubscription`, `ChannelInvitation`), migrations `0001_initial` and `0002_seed_delivery_mediums` (seeding `EMAIL`, `SMS`, `WHATSAPP`, `PUSH`, `WEB_BROADCAST`).
- Exposed `/api/v1/channels/`, `/api/v1/channels/publishing/`, and `/api/v1/portal/{channels,subscriptions,invitations}/` endpoints with strict tenant isolation and SHA-256 invitation token hashing.
- Replaced `ChannelDiscoveryShell.tsx` stub with full API-backed Discovery, Subscriptions, and Invitations tabs (`frontend/src/api/channels.ts`) and wired `subscribedCount` in `RecipientDashboard.tsx`.
- Verified **152/152** automated tests (`60` Django + `42` AI service + `50` Vitest), `makemigrations --check`, `tsc && vite build`, and isolated browser E2E. Stage 2 has **not** started.

## [Audit & Foundation Preparation] — 2026-12-08
### Audited & Verified Baseline
- Completed full repository and documentation audit of Milestone 1 and Milestone 2 (`147/147` automated tests passing: `57` Django + `41` AI service + `49` Vitest; `makemigrations --check` clean; `tsc` & `vite build` clean).
- Consolidated and reconciled root continuity documents ([PROJECT_CONTEXT.md](file:///Users/krish/Desktop/INFOSYS/PROJECT_CONTEXT.md), [DECISION_REGISTER.md](file:///Users/krish/Desktop/INFOSYS/DECISION_REGISTER.md), [IMPLEMENTATION_STATUS.md](file:///Users/krish/Desktop/INFOSYS/IMPLEMENTATION_STATUS.md), [NEXT_STEPS.md](file:///Users/krish/Desktop/INFOSYS/NEXT_STEPS.md)) without deleting historical documents.
- Created Milestone 3 planning and traceability artifacts ([MILESTONE_3_PLAN.md](file:///Users/krish/Desktop/INFOSYS/MILESTONE_3_PLAN.md), [MILESTONE_3_REQUIREMENTS_TRACEABILITY.md](file:///Users/krish/Desktop/INFOSYS/MILESTONE_3_REQUIREMENTS_TRACEABILITY.md)).
- Completed Multilingual Frontend Audit (identifying 5/13 implemented static UI dictionaries, `bn.ts` empty key, 6 unlocalized staff/dashboard components, and scope for 22 scheduled Indian languages).
- Completed Conditional Voice Agent Feasibility Assessment (recommending exclusion/deferral due to lack of permanently free, zero-billing-risk TTS across all 22 scheduled Indian languages).
