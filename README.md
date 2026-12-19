# LingoCast

**Official Project Title:** *AI-Powered Multilingual Public Awareness and Mass Communication Platform*

LingoCast is a multi-tenant public awareness and mass communication platform designed for government departments, educational institutions, healthcare agencies, NGOs, and civic organizations. It enables authorized teams to plan campaigns, segment audiences, generate and translate multilingual content across 13 Indian languages (including Urdu RTL), distribute communications across multiple channels, and track delivery, recipient feedback, and engagement analytics.

> **Documentation Entry Points:**
> - **[README.md](file:///Users/krish/Desktop/INFOSYS/README.md)** — Architecture, setup, configuration, testing, and current operational state.
> - **[IMPLEMENTATION_JOURNEY.md](file:///Users/krish/Desktop/INFOSYS/IMPLEMENTATION_JOURNEY.md)** — Chronological engineering history and architectural decisions.
> - **[SYNTHETIC_CONTACTS.md](file:///Users/krish/Desktop/INFOSYS/SYNTHETIC_CONTACTS.md)** — Directory of synthetic organizations, staff accounts, recipient accounts, and audience records.

---

## 1. Project Objectives

- Provide organization-isolated campaign planning, audience management, and rule-based demographic segmentation.
- Support AI-assisted content drafting with dynamic personalization placeholders (`{{recipient_name}}`, `{{city}}`, `{{state}}`, `{{organization_name}}`, `{{contact_info}}`, `{{date}}`), demographic adaptation (`rural`, `urban_youth`, `elderly`), compliance checks, sentiment/tone analysis, and 13-language NMT translation with strict cost guards.
- Enforce role-based access control (Organization Admin, Campaign Manager, Communication Specialist) separated from global Registered Recipient accounts, with cross-role campaign assignment and collaboration.
- Coordinate multi-channel distribution (`Email`, `SMS`, `WhatsApp`, `Push`, `Web Broadcast`) with bounded retries, idempotency, and fail-closed real-delivery safety controls.
- Capture genuine recipient engagement (`OPEN`, `CLICK`, `PARTICIPATION`, `RESPONSE`, `VIEW`), feedback sentiment, and organization-scoped analytics.

---

## 2. Core Features

- **Public Landing Page (`/`):** Public introduction with role-aware navigation (`/register`, `/login`, `/app/dashboard`, `/portal`), interactive multilingual campaign preview, and 13-language support.
- **Multi-Tenant Organization & RBAC:** Staff users can belong to multiple organizations with scoped roles; `OrgSwitcher` updates active tenant context and refreshes analytics. Organization Admins and Campaign Managers can list assignable staff (`/api/v1/campaigns/assignable-staff/`) and assign Communication Specialists to collaborate on campaigns.
- **Audience & Segmentation:** CRUD + CSV import for `AudienceRecord`, optional linking to global `Recipient` accounts, and dynamic `AudienceSegment` query evaluation.
- **Campaigns, Templates & Content Studio:** Reusable `CommunicationTemplate` library with whitelisted placeholders (`ALLOWED_PLACEHOLDERS`), AI generation with automatic backup-model fallback, inline editing of generated multilingual variants (`PATCH /api/v1/campaigns/{id}/contents/{content_id}/`), two-tier content review (`PENDING_REVIEW` → `APPROVED` / `REVISION_REQUIRED`), and campaign lifecycle (`DRAFT`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `SCHEDULED`, `RUNNING`, `COMPLETED`, `CANCELLED`).
- **AI Content & Translation Microservice (`ai_service/`):** Stateless FastAPI service integrating Google Gemini (with configurable primary + fallback models) and Google Cloud Translation (Standard NMT) with SHA-256 caching, deduplication, and daily/monthly character caps.
- **Multi-Channel Distribution & Citizen Portal (`/portal`):** Asynchronous Celery distribution jobs with automatic language matching, `SENT`/`DELIVERED`/`FAILED` terminal job tracking, genuine in-app `Web Broadcast` inbox, channel discovery/subscriptions/invitations, feedback submission, and native Web Push subscription management.
- **Engagement & Analytics (`/app/analytics`):** Database-aggregated KPIs, channel performance, demographic breakdown, and sentiment summaries.

---

## 3. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript (strict), Vite 6, Material UI v6, React Router v7, Redux Toolkit, Axios, React Hook Form, Zod, Lucide React, Recharts, Vitest |
| **Backend** | Python 3.14, Django 6.1, Django REST Framework, Simple JWT (`DualJWTAuthentication`), `django-filter`, `drf-spectacular`, `pywebpush`, `pytest-django` |
| **Async & Broker** | Celery 5, Redis 7 |
| **Database** | PostgreSQL 16 |
| **AI Microservice** | FastAPI, Pydantic, `google-genai`, Google Cloud Translation v3 (Standard NMT) |

---

## 4. High-Level Architecture

```
React 19 + MUI Frontend (Vite, :3000)
        │  REST / JSON + JWT + X-Organization-Id
        ▼
Django + DRF Backend (:8000) ──► PostgreSQL 16 (Authoritative Persistence & RBAC)
        │
        ├──► Redis (:6379) ◄──► Celery Worker (AI tasks, Distributions, Feedback Sentiment)
        │                              │
        │                              ├──► External Channels (Gated by safety.py: Gmail SMTP, Web Push, Meta Cloud API)
        │                              ▼
        └──────────────────────► FastAPI AI Service (:8001, Stateless)
                                       ├──► Google Gemini (Primary + Fallback Models)
                                       └──► Google Cloud Translation (Standard NMT)
```

- **Django owns PostgreSQL persistence, tenant isolation, and business rules.** FastAPI never connects directly to PostgreSQL.
- **Frontend guards are usability aids only;** all authorization and tenant scoping are enforced server-side.

---

## 5. Repository Structure

```
INFOSYS/
├── README.md                        # Primary project guide (this file)
├── IMPLEMENTATION_JOURNEY.md        # Chronological engineering & decision log
├── SYNTHETIC_CONTACTS.md            # Directory of synthetic staff, recipients, and audience records
├── docker-compose.yml               # Local PostgreSQL, Redis, backend, Celery, ai_service
├── package.json                     # Root convenience npm scripts
├── .env.example                     # Root environment template
├── .gitignore
├── backend/
│   ├── lingocast/                   # Django settings, root URLs, Celery app
│   ├── apps/
│   │   ├── core/                    # DualJWTAuthentication, 13-language catalog, seed commands
│   │   ├── authentication/          # StaffUser, Recipient, login/register/refresh/me
│   │   ├── organizations/           # Organization, OrganizationMembership
│   │   ├── audience/                # AudienceRecord + CSV import
│   │   ├── segments/                # AudienceSegment + Q-object evaluator
│   │   ├── templates/               # CommunicationTemplate + whitelisted placeholders
│   │   ├── campaigns/               # Campaign, CampaignContent, portal inbox views
│   │   ├── ai/                      # AITask orchestration & FastAPI client
│   │   ├── channels/                # Unified Channel, subscriptions, invitations
│   │   ├── distributions/           # DistributionJob, DeliveryRecord, safety.py, adapters, webhooks
│   │   └── engagement/              # EngagementEvent, RecipientFeedback, analytics
│   ├── requirements.txt
│   └── tests/                       # Django pytest suites
├── ai_service/
│   ├── app/                         # FastAPI routes, schemas, Gemini & Translation providers
│   ├── requirements.txt
│   └── tests/                       # AI service pytest suites
└── frontend/
    ├── public/                      # Logo assets + Web Push service worker (sw.js)
    └── src/                         # React app, MUI theme, 13 i18n dictionaries, Vitest suites
```

---

## 6. Local Development Prerequisites

- **Python:** 3.11+ (verified locally on Python 3.14)
- **Node.js:** 20+ and `npm`
- **PostgreSQL:** 16 (local or via `docker-compose.yml`)
- **Redis:** 7 (local or via `docker-compose.yml`)
- **Docker & Docker Compose** *(recommended for Postgres, Redis, and `ai_service`)*

---

## 7. Installation & Setup

### 1. Database & Broker (Docker Compose)
```bash
docker compose up -d db redis
```

### 2. Backend Setup
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. AI Service Setup
```bash
cd ai_service
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Frontend Setup
```bash
cd frontend
npm install
```

---

## 8. Environment Configuration Overview

Copy [.env.example](file:///Users/krish/Desktop/INFOSYS/.env.example), [backend/.env.example](file:///Users/krish/Desktop/INFOSYS/backend/.env.example), and [ai_service/.env.example](file:///Users/krish/Desktop/INFOSYS/ai_service/.env.example) to `.env` in their respective directories. **Never commit `.env` files or secrets.**

Key environment variable groups:
- **Django Core & DB:** `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `CORS_ALLOWED_ORIGINS`, `ACCESS_TOKEN_LIFETIME_MINUTES`, `REFRESH_TOKEN_LIFETIME_DAYS`, `REDIS_URL`
- **AI Inter-Service & Providers (`ai_service/`):** `AI_SERVICE_URL`, `INTERNAL_SERVICE_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODELS`, `GEMINI_TIMEOUT_SECONDS`, `GEMINI_MAX_RETRIES`, `TRANSLATION_ENABLED=false`, `TRANSLATION_MAX_DAILY_CHARS`, `TRANSLATION_MAX_MONTHLY_CHARS`, `GOOGLE_CLOUD_PROJECT_ID`, `GOOGLE_APPLICATION_CREDENTIALS`
- **Delivery Safety Controls (`backend/`):**
  - `REAL_DELIVERY_ENABLED=False` *(global kill switch; defaults off)*
  - `EMAIL_DELIVERY_MODE=SIMULATED`, `SMS_DELIVERY_MODE=SIMULATED`, `WHATSAPP_DELIVERY_MODE=SIMULATED`, `PUSH_DELIVERY_MODE=SIMULATED`, `WEB_BROADCAST_DELIVERY_MODE=SIMULATED`
  - `REAL_DELIVERY_ALLOWLIST_EMAILS`, `REAL_DELIVERY_ALLOWLIST_PHONES`, `REAL_DELIVERY_ALLOWLIST_RECIPIENT_IDS`, `REAL_DELIVERY_MAX_PER_JOB`
- **Gmail SMTP (`backend/`):** `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM_ADDRESS`, `EMAIL_FROM_NAME`, `EMAIL_USE_TLS`, `SMTP_TIMEOUT_SECONDS`
- **Native Web Push (`backend/`):** `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_CLAIM_EMAIL`
- **WhatsApp Cloud API (`backend/`, deferred):** `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_BUSINESS_ACCOUNT_ID`, `WHATSAPP_API_VERSION=v25.0`, `WHATSAPP_APP_SECRET`, `WHATSAPP_WEBHOOK_VERIFY_TOKEN`, `WHATSAPP_TIMEOUT_SECONDS`

---

## 9. Database Setup & Migrations

```bash
cd backend
PYTHONPATH=. ./.venv/bin/python manage.py migrate
PYTHONPATH=. ./.venv/bin/python manage.py makemigrations --check --dry-run
```

To seed the deterministic synthetic dataset into a local dev database (never target production):
```bash
LINGOCAST_SYNTHETIC_PASSWORD='<local-dev-password>' PYTHONPATH=. ./.venv/bin/python manage.py seed_synthetic_ecosystem --seed 42
```

---

## 10. Starting Services Locally

Run each service in a separate terminal from the repository root:

1. **PostgreSQL, Redis & AI Service (`:8001`):** `docker compose up -d db redis ai_service`
2. **Django Backend (`:8000`):**
   ```bash
   PYTHONPATH=backend ./backend/.venv/bin/python backend/manage.py runserver 127.0.0.1:8000
   ```
3. **Celery Worker:**
   ```bash
   cd backend && PYTHONPATH=. ./.venv/bin/celery -A lingocast worker -l info
   ```
4. **React Frontend (`:3000`):**
   ```bash
   npm run dev --prefix frontend
   ```

---

## 11. Running Automated Tests

- **Backend (`backend/`):** `PYTHONPATH=. ./.venv/bin/pytest -q`
- **AI Service (`ai_service/`):** `PYTHONPATH=. ./.venv/bin/pytest tests -q`
- **Frontend (`frontend/`):**
  ```bash
  npm test
  npm run typecheck
  npm run build
  ```

*(All automated external-provider tests use mocks/test doubles and never send real messages.)*

---

## 12. Supported Languages (Canonical 13)

LingoCast supports 13 Indian languages across backend normalization, AI translation, and complete frontend UI dictionaries:

| Code | Language | Script / Direction | Code | Language | Script / Direction |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `en` | English | Latin (LTR) | `kn` | Kannada (`ಕನ್ನಡ`) | Kannada (LTR) |
| `hi` | Hindi (`हिन्दी`) | Devanagari (LTR) | `ml` | Malayalam (`മലയാളം`) | Malayalam (LTR) |
| `ur` | Urdu (`اردو`) | Arabic (**RTL**) | `gu` | Gujarati (`ગુજરાતી`) | Gujarati (LTR) |
| `bn` | Bengali (`বাংলা`) | Bengali (LTR) | `pa` | Punjabi (`ਪੰਜਾਬੀ`) | Gurmukhi (LTR) |
| `mr` | Marathi (`मराठी`) | Devanagari (LTR) | `or` | Odia (`ଓଡ଼ିଆ`) | Odia (LTR) |
| `te` | Telugu (`తెలుగు`) | Telugu (LTR) | `as` | Assamese (`অসমীয়া`) | Bengali-Assamese (LTR) |
| `ta` | Tamil (`தமிழ்`) | Tamil (LTR) | | | |

---

## 13. Delivery-Channel Implementation Status

| Medium | Default Mode | Implementation Status | Verification Notes |
| :--- | :--- | :--- | :--- |
| **Web Broadcast** | Genuine In-App | Complete | Persisted `DeliveryRecord` rows rendered live in `/portal/communications`. |
| **Email** | `SIMULATED` | `GmailSMTPEmailAdapter` (`smtp.gmail.com:587` STARTTLS) | Controlled `REAL_SANDBOX` delivery verified (`DeliveryStatus.SENT` + inbox receipt); mock suite passes. |
| **Push** | `SIMULATED` | `NativeWebPushAdapter` (`pywebpush` + VAPID) + `sw.js` | Mocked backend & Vitest suites pass; live browser push verification pending VAPID keys. |
| **WhatsApp** | `SIMULATED` | `WhatsAppCloudAPIAdapter` + signed webhook implemented | **Explicitly deferred:** must remain `SIMULATED`; Meta account setup is not a pending task. |
| **SMS** | `SIMULATED` | `SimulatedSMSAdapter` | Deferred (requires TRAI DLT / paid telecom gateway). |

---

## 14. AI Provider Integration Overview

- **Content Generation:** Google Gemini via `ai_service/` (`GEMINI_MODEL` primary with automatic `GEMINI_FALLBACK_MODELS` failover on `503`/`504`/`429`/`404`) for parameterized drafts (`AWARENESS`, `EMERGENCY`, `EDUCATIONAL`, `ORGANIZATIONAL`) and demographic personalization, including `{{...}}` placeholder injection and resilient JSON extraction.
- **Translation:** Google Cloud Translation v3 (Standard NMT) behind `TranslationProviderInterface` (with AI4Bharat IndicTrans2 architectural compatibility retained) and `{{ placeholder }}` protection.
- **Cost Protection:** `TRANSLATION_ENABLED=false` by default, SHA-256 caching, in-flight deduplication, and daily/monthly character limits.

---

## 15. Security & Credential Handling

- All secrets (`SECRET_KEY`, `GEMINI_API_KEY`, `SMTP_PASSWORD`, `VAPID_PRIVATE_KEY`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_APP_SECRET`) live exclusively in gitignored `.env` files or mounted secret files (`secrets/`).
- Real delivery fails closed when `REAL_DELIVERY_ENABLED` is `False`, configuration is invalid, a destination is synthetic (`@example.org`, `.local`), or `REAL_SANDBOX` allowlist / `REAL_DELIVERY_MAX_PER_JOB` checks fail.
- Destinations are masked in logs and secrets are never persisted in `DeliveryAttempt.error_message` or API responses.

---

## 16. Known Limitations

- **SMTP Delivery Semantics:** Gmail SMTP sets `DeliveryStatus.SENT` upon submission; it cannot independently confirm inbox placement or opens.
- **WhatsApp & SMS:** Both remain `SIMULATED` in active use; `WHATSAPP` real delivery is intentionally deferred.
- **Voice / TTS:** Excluded from scope.
- **Deployment:** Not yet deployed; Celery worker + Redis architecture requires non-serverless or hybrid hosting when deployment is later scoped.
