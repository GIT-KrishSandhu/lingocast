# LingoCast — Project Context (Source of Truth)

## Product identity
- Product/website brand: **LingoCast**.
- Project title for academic/official documentation: **AI-Powered Multilingual Public Awareness and Mass Communication Platform**.
- Brand palette supplied by project owner:
  - Dominant/background: `#FEF3E2` (warm cream background)
  - Secondary: `#FFCB56` (warm yellow emphasis)
  - Accent/info: `#73A5CA` (soft blue information/action)
  - Neutral/text: `#2A1A0E` (deep cocoa primary text and high-contrast controls)
- Material UI is the single component/styling system. Palette is applied through centralized theme tokens.
- Vector logo assets: `lingocast-logo.svg`, `lingocast-mark.svg`, `favicon.svg`.

## Project statement
Build an AI-powered multilingual public awareness and mass communication platform for government departments, educational institutions, healthcare agencies, NGOs and large organizations. It supports creating, translating, personalizing, distributing and monitoring announcements, awareness campaigns, emergency alerts, policy updates and public-service information across email, SMS, WhatsApp, mobile notifications, websites and social media.

## Official milestones — exactly four
1. **Audience Management & Campaign Planning** (Weeks 1–2): audience database, registration/authentication/RBAC, segmentation, campaign creation and reusable templates/content libraries.
2. **AI Content Generation & Multilingual Communication Engine** (Weeks 3–4): LLM content generation, Indian-language translation, personalization, sentiment-aware optimization, quality/compliance validation and FastAPI services.
3. **Multi-Channel Distribution & Engagement Analytics Platform** (Weeks 5–6): Email, SMS, WhatsApp Business API, Push and Web Broadcast; scheduling, delivery status/failures/retries, engagement metrics, feedback/sentiment and dashboards.
4. **System Integration, Testing & Project Finalization** (Weeks 7–8): end-to-end, load/stress and security testing; UX refinement; architecture/workflow/API/deployment/analytics documentation; final presentation and demo.

No fifth milestone is permitted. **Milestone 1, Milestone 2, and Milestone 3 (Stage 0, 13-language localization, Stage 1, Stage 2, Stage 3 + Stabilization, and Stage 4 Analytics Dashboards) are complete and verified** (**172/172** automated tests + live isolated browser E2E). **Milestone 4 (System Integration, Testing & Project Finalization)** is the final remaining milestone.

## Official Milestone 1 workstreams (All 5 Completed & Verified)
1. Project Initialization and Environment Setup.
2. User Authentication, Registration and Role-Based Access Control.
3. Audience Management and Audience Database Development.
4. Audience Segmentation and Campaign Planning.
5. Communication Templates, Integration and Testing.

## Official Milestone 2 work areas (All 5 Completed & Verified)
1. Reusable Prompt Templates & Parameterized Content Generation (`gemini-3.8-flash`).
2. 13-Language Multilingual Translation Engine & Multi-Variant Fan-Out (`en`, `hi`, `ur` RTL, `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`).
3. Audience Demographic Personalization (Rural, Urban Youth, Elderly).
4. Sentiment, Tone & Reading Ease Optimization (Flesch Score, Formality, Empathy, Urgency).
5. Automated Quality & Compliance Validation Engine & Human Review/Approval Workflow.

## Official end-to-end workflow
Campaign creation → audience selection and segmentation → AI content generation → multilingual translation and personalization → communication channel selection → automated distribution → engagement tracking and feedback → analytics and campaign performance dashboard.

## Personas
- **Organization Administrator:** full authority within their own organization; staff and membership administration; campaign approval; operational oversight; no cross-organization access.
- **Campaign Manager:** creates and manages campaigns, audiences, segments, and content within assigned organization; submits campaigns for approval.
- **Communication Specialist / Communication Team:** manages reusable templates and prepares content within assigned campaigns; cannot approve or distribute.
- **Registered Recipient:** external global account; logs into recipient portal, discovers/subscribes to eligible publishing channels and receives relevant communication.

## Multi-organization model
- Multiple independent organizations share one platform.
- Staff users are associated with organizations through memberships (`OrganizationMembership`).
- A staff user may have memberships in more than one organization, but each membership and its role are organization-scoped. Active organization is selected per session/context.
- A recipient has one global platform identity (`Recipient`) and can subscribe to publishing channels across organizations.
- Audience records (`AudienceRecord`) are owned by one organization and isolated by tenant scope. An audience record may optionally link to a global recipient.

## System architecture and technology
- **Frontend:** React 19, TypeScript (strict mode), Vite 6, Material UI (single styling/component system), React Router v7, Redux Toolkit, Axios, React Hook Form, Zod, Lucide React, Recharts, Vitest.
- **Backend application:** Python, Django, Django REST Framework (DRF), Simple JWT, PostgreSQL, django-filter, drf-spectacular. Owns all application logic and persistence.
- **AI processing service:** Dedicated stateless FastAPI microservice (`ai_service/`) running on port 8001. Powered by Google Gemini API (`gemini-3.8-flash`) for content generation and Google Cloud Translation (Standard NMT) with provider-independent translation interface and rigorous cost protection (caching, deduplication, character accounting, daily/monthly budget caps, default disabled state). Retains AI4Bharat IndicTrans2 architecture for provider flexibility. Does not connect directly to PostgreSQL.
- **Async execution:** Celery workers consuming from Redis broker (`redis:7-alpine` in Docker or local Redis). Orchestrated via Django `apps.ai` with `AITask` lifecycle model (`QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`), asynchronous worker task `execute_ai_task`, bounded exponential retries for transient errors, immediate terminal failure for permanent errors, idempotency protection, and transactional persistence directly into Django's `CampaignContent`. Fast polling provided via `GET /api/v1/ai-tasks/<id>/status/`.
- **Database:** PostgreSQL with organization-level tenant isolation enforced by Django.
- **Language catalog (Canonical 13 Languages):** English (`en`/`eng_Latn`), Hindi (`hi`/`hin_Deva`), Urdu (`ur`/`urd_Arab`, RTL), Bengali (`bn`/`ben_Beng`), Marathi (`mr`/`mar_Deva`), Telugu (`te`/`tel_Telu`), Tamil (`ta`/`tam_Taml`), Kannada (`kn`/`kan_Knda`), Malayalam (`ml`/`mal_Mlym`), Gujarati (`gu`/`guj_Gujr`), Punjabi (`pa`/`pan_Guru`), Odia (`or`/`ory_Orya`), Assamese (`as`/`asm_Beng`), plus static frontend UI dictionaries for `en`, `ur` (RTL), `hi`, `bn`, and `as` with explicit fallback notice for pending UI dictionaries and navbar Globe language switching persisted via `/api/v1/me/`.
- **Communications & Demo Delivery:** Full multi-channel delivery adapters (`Email`, `SMS`, `WhatsApp`, `Push`, `Web Broadcast`) and analytics are scheduled for Milestone 3; a minimal Milestone-3-compatible local/demo in-app delivery workflow (`CampaignDeliveryRecord` + `/api/v1/portal/communications/`) supports M1/M2 end-to-end verification of approved multilingual alert delivery into the recipient portal.
- **Local environment:** Docker Compose for local development.

## Development constraints
- Django owns PostgreSQL persistence and business rules; FastAPI is stateless.
- Frontend role guards are usability aids; backend authorization is authoritative.
- Staff and recipients are distinct actor types.
- Staff accounts are provisioned by Organization Admin; Recipient registration is public.
- No social feeds, forums, billing, or unrequested features.
