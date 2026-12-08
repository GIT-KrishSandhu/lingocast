# Decision Register — LingoCast v2

Status labels: **APPROVED** = explicitly selected by project owner; **FINALIZED DEFAULT** = completed at owner's request to unblock delivery; **DEFERRED** = intentionally left open.

## A. Explicitly approved by owner

| Area | Decision |
|---|---|
| Official scope | Exactly four Infosys milestones; technical subtasks trace to official requirements. |
| Organization model | Multiple independent organizations with organization-scoped data and permissions. |
| Personas | Organization Administrator, Campaign Manager, Communication Specialist/Team, Registered Recipient. |
| Recipient identity | One global recipient account across organizations; separate from organization-owned audience records. |
| Audience-recipient relation | At most one audience record per recipient per organization; audience record may exist without a recipient. |
| Import linking | Imported audience record may link to existing registered recipient when email matches. |
| Backend | Django + DRF primary application backend; FastAPI dedicated AI service. |
| Persistence | Django owns PostgreSQL data; FastAPI has no direct application DB access. |
| Async | Celery + Redis; Redis broker, Celery workers/task execution. |
| AI lifecycle | Django creates task record before enqueue; workers call FastAPI; Django logic persists result. |
| AI task statuses | Queued, Processing, Completed, Failed; retry metadata separate. |
| Retry behavior | Automatic retries only for temporary errors, bounded count. |
| Internal service auth | Short-lived internal service tokens. |
| Frontend task updates | Polling; user sees processing then final result. |
| Duplicate execution | Idempotency/duplicate execution protection. |
| API | REST/JSON, `/api/v1/`, consistent validation, pagination, filtering and OpenAPI. |
| Development/deployment | Docker development; strictly free-tier deployment; provider selected later. |
| Channel model | One unified `Channel` entity for publishing channels and delivery mediums. |
| Channel ownership | Publishing channels organization-owned; delivery-medium entries platform-defined. |
| Channel visibility | Public publishing channels discoverable/subscribable; private channels invitation/authorized membership; hidden unless recipient has discovery permission. |
| Campaign delivery | Campaign may use publishing-channel path, direct delivery-medium path, or both. |
| Campaign/template | Selecting reusable template copies content to campaign-specific content; existing campaign content is unaffected by later template edits. |
| Template provenance | `CampaignContent` has no source-template reference. |
| Campaign-template association | Keep `CampaignTemplate` to record template selection; it does not drive content inheritance. |
| Delivery granularity | One `DeliveryRecord` per recipient-target and channel/medium; retries are `DeliveryAttempt` children. |
| Feedback | Feedback must reference a campaign; delivery association optional. |
| Delivery target | `DeliveryRecord` may reference `AudienceRecord`, `Recipient`, or both; at least one is required. |
| Brand name | Product/website brand is **LingoCast**. Official academic project title remains unchanged in formal documentation. |
| Brand palette | Dominant `#FEF3E2`, secondary `#FFCB56`, accent `#73A5CA`, neutral `#2A1A0E`. |
| Logo asset | Generate and use a simple SVG app logo and favicon in the supplied palette. |
| AI provider & model | Google Gemini API with `gemini-3.8-flash` as strictly approved model. Confirmed by project owner; no downgrade, substitution, or fallback models permitted. Credential managed via `GEMINI_API_KEY`. Verified live connectivity with provider-capacity transient error handling. |
| Translation engine | Google Cloud Translation (Standard NMT) approved as active provider; AI4Bharat IndicTrans2 preserved via `TranslationProviderInterface`. |
| Translation cost safeguards | Multi-layered protection: canonical SHA-256 caching, in-flight request deduplication, unicode character accounting (including whitespace per Google rules), daily/monthly usage caps, and disabled by default (`TRANSLATION_ENABLED=false`). |
| Target deployment platform | Vercel approved for frontend and backend, subject to documented serverless constraints (Celery daemon and local Redis are incompatible with pure Vercel serverless functions). |
| Language catalog (expanded from initial 12 to 13 languages) | Canonical 13-language catalog across backend (`apps.core.languages`), AI service (`catalog.py`), and frontend (`src/i18n/languages.ts`): English (`en`), Hindi (`hi`), Urdu (`ur` / `urd_Arab`, RTL), Bengali (`bn`), Marathi (`mr`), Telugu (`te`), Tamil (`ta`), Kannada (`kn`), Malayalam (`ml`), Gujarati (`gu`), Punjabi (`pa`), Odia (`or`), Assamese (`as`), all verified with live Google Cloud Translation NMT support (`TRANSLATION_MAX_TARGET_LANGUAGES=12`). |
| Frontend localization & RTL UX | Navbar global Globe language selector (`LanguageSelector`) across Auth, Staff, and Recipient portals persisted via `PATCH /api/v1/me/` (`preferred_language` added to `StaffUser` alongside `Recipient`), powered by zero-cost static frontend dictionaries across **all 13 approved languages** (`en`, `hi`, `ur` RTL, `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`) with Material UI RTL (`dir="rtl"`). |
| Voice Agent / TTS | **EXCLUDED** from Milestone 3: no permanently free, zero-billing-risk TTS API guarantees all 22 scheduled Indian languages. |
| Multi-actor JWT refresh | Custom `MultiActorTokenRefreshView` on `/api/v1/auth/token/refresh/` inspects `actor_type` (`staff` vs `recipient`) and resolves against `StaffUser` or `Recipient`, preventing SimpleJWT `AUTH_USER_MODEL` `DoesNotExist` 500 errors on Recipient token refresh. |
| Local/Demo In-App Delivery (M3-compatible bridge) | Minimal `CampaignDeliveryRecord` (`campaign_delivery_records`) enables Org Admins and Campaign Managers (and assigned Specialists when sending approved variants) to dispatch local/demo in-app alerts from `APPROVED` `CampaignContent` variants to eligible org-scoped `AudienceRecord`/`Recipient` targets (`/campaigns/<id>/contents/<cid>/send-demo/`), dynamically rendered in the recipient's current `preferred_language` on `GET /api/v1/portal/communications/` without pre-implementing full Milestone 3 external channel adapters or analytics. |
| AI infrastructure budget | Strictly free tier and free infrastructure only. Google Cloud billing required for Translation API even under free tier credit; hard spend caps enforced at application layer. |
| Multilingual variant lineage | `CampaignContent` uses self-referencing `parent_content` foreign key to link translated variants back to source campaign content while preserving independent snapshot immutability. |
| Content approval workflow | Two-tier gate: Communication Specialists can submit content for review (`PENDING_REVIEW`) but cannot approve/reject. Only Organization Administrators and Campaign Managers can approve (`APPROVED`) or request changes (`REVISION_REQUIRED`). |
| Automated compliance engine | Channel-specific length constraints (SMS 160, Push 100, WhatsApp 1024, Email 5000), emergency helpline verification, non-partisan validation, and quality score (0-100) evaluation stored on `CampaignContent`. |
| Demographic personalization | AI-driven adaptation for target profiles (`rural` for colloquial/accessible, `urban_youth` for dynamic/concise, `elderly` for respectful/structured) with explicit demographic metadata preservation. |
| Sentiment & reading ease analysis | Multi-dimensional scoring assessing sentiment polarity, tone classification, empathy, urgency, and Flesch reading ease score. |

## B. Finalized defaults — selected to unblock implementation

| Area | Finalized default | Reason |
|---|---|---|
| Frontend UI system | Material UI only; omit Tailwind initially | Avoid overlapping UI/styling systems from suggestion list. |
| Campaign segments | Many-to-many: a campaign may target multiple saved segments | Supports combined targeting and the segment association requirement. |
| Segment criteria | Validated JSON rule groups with AND/OR; only approved audience fields and engagement fields when available | Supports combined filters without an unrequested custom rule engine. |
| Campaign template cardinality | Many-to-many selection history; campaign may select multiple templates | Supports language/format variants; content remains independently copied. |
| Campaign approval | Campaign Manager submits; Organization Administrator approves/rejects | Minimal approval gate consistent with “before campaign approval” wording. |
| Communication Specialist assignment | Specialist prepares templates and content only for explicitly assigned campaigns; cannot approve or distribute | Honors persona boundary. |
| Campaign status | `DRAFT` → `IN_REVIEW` → `APPROVED` → `SCHEDULED`/`RUNNING` → `COMPLETED`; `REJECTED`/`CANCELLED` alternatives | Small lifecycle for planning and approval. |
| Staff membership | Unique `(organization, staff_user)` membership; one role per membership initially | Simple tenant-scoped RBAC; role changes are membership updates. |
| Staff multi-org | One staff identity may hold memberships in multiple organizations; active organization selected per session/context | Compatible with org-bound membership. |
| Recipient email match | Normalize case/whitespace; link only to a unique verified email match; if ambiguous/unverified, leave unlinked and report for review | Avoids accidental account merges while preserving approved matching behavior. |
| Email uniqueness | Staff email unique platform-wide; recipient email unique platform-wide; audience email duplicate checks organization-scoped | Appropriate identity and tenant boundaries. |
| Invitation | Invite by email; store token hash, expiry and accepted timestamp; accept only after recipient authenticates/registers with matching email | Minimal secure private-channel invitation. |
| Channel subscription | Unique active/current subscription per `(recipient, channel)`; unsubscribe retains history | Avoid duplicate subscriptions and preserve auditability. |
| Distribution job | One job per campaign execution/scheduled run; each job snapshots target/channel deliveries | Supports rescheduling/re-runs without mutating past delivery history. |
| Delivery target integrity | At least one target FK; if both, they must resolve to the same linked person; audience and campaign organization must match | Enforces selected Option A safely. |
| Delivery retries | Initial attempt plus bounded automatic retries for transient failures; configurable retry policy, default 3 total attempts | Bounded, operationally simple default; tune during testing. |
| Engagement events | Enumerated `OPEN`, `CLICK`, `RESPONSE`, `PARTICIPATION`, `VIEW`; record only when supported by simulated channel/portal event | Matches official metrics without claiming unsupported tracking. |
| Feedback | Feedback categories `GENERAL`, `QUESTION`, `COMPLAINT`, `SUGGESTION`; free-text optional; campaign required | Minimal feedback capture; avoid inventing community features. |
| Feedback analysis | Optional 0..1 current `FeedbackAnalysis` per feedback in initial version | Enables sentiment analysis while keeping raw feedback authoritative. |
| Polling | 3-second initial interval, exponential backoff capped at 15 seconds; stop on terminal state or after 5 minutes and show refresh action | Modest polling consistent with approved preference; can tune after UX tests. |
| JWT | Short access token (15 minutes target; `ACCESS_TOKEN_LIFETIME_MINUTES` defaults to `1440` in `settings.py` for local API testing), refresh token (7 days), rotation/blacklist where supported; in-memory access token on frontend. | Secure initial default; confirm production 15-min override in `.env` before deployment. |
| IDs and timestamps | UUID primary keys; timezone-aware UTC timestamps | Stable identifiers and consistent cross-service behavior. |
| Soft deletion | Deactivate business records where history matters; preserve delivery/engagement/feedback audit records | Avoid destructive loss of communication history. |

| Template Placeholders | Strict whitelist: `recipient_name`, `organization_name`, `campaign_title`, `preferred_language`, `state`, `city`, `date`, `contact_info`. Arbitrary token evaluation rejected with 400 Bad Request. | Prevents template injection vulnerabilities while covering all required personalization fields. |
| Template Copy Semantics | `CampaignContent` model has no `template_id` FK. Template selection creates `CampaignTemplate` audit link and clones current subject/body into independent `CampaignContent`. Source template updates do not mutate campaign content. | Strictly fulfills approved architecture and prevents accidental content corruption during active campaigns. |
| Communication Specialist Access | Communication Specialists have organization-wide read/write access to reusable templates, but can only view and prepare campaign-specific content for campaigns to which they are explicitly assigned via `CampaignAssignment`. | Adheres strictly to persona boundary and operational separation of duties. |

## C. Deferred — deliberately not decided here
- Hosting provider and exact free-tier deployment topology: verify current limits before selecting.
- Real communication providers/credentials and production sending: outside simulated initial phase.
- IndicTrans2 model serving topology: local distilled 200M vs Hugging Face free space inference endpoint.
- Detailed retention periods, legal jurisdiction and organization-specific compliance policy: require owner/business/legal input.
- Production retry backoff and rate limits: initial default above, tune with integration/load tests.

## D. Supersession rule
If the owner changes an approved decision, update this register and all affected diagrams/contracts in the same task. Do not leave conflicting copies in the project.
