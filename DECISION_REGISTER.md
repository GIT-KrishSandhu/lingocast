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
| JWT | Short access token (15 minutes), refresh token (7 days), rotation/blacklist where supported; secure HttpOnly cookie preferred for refresh | Secure initial default; confirm actual deployment cookie/CORS setup during backend implementation. |
| IDs and timestamps | UUID primary keys; timezone-aware UTC timestamps | Stable identifiers and consistent cross-service behavior. |
| Soft deletion | Deactivate business records where history matters; preserve delivery/engagement/feedback audit records | Avoid destructive loss of communication history. |

| Template Placeholders | Strict whitelist: `recipient_name`, `organization_name`, `campaign_title`, `preferred_language`, `state`, `city`, `date`, `contact_info`. Arbitrary token evaluation rejected with 400 Bad Request. | Prevents template injection vulnerabilities while covering all required personalization fields. |
| Template Copy Semantics | `CampaignContent` model has no `template_id` FK. Template selection creates `CampaignTemplate` audit link and clones current subject/body into independent `CampaignContent`. Source template updates do not mutate campaign content. | Strictly fulfills approved architecture and prevents accidental content corruption during active campaigns. |
| Communication Specialist Access | Communication Specialists have organization-wide read/write access to reusable templates, but can only view and prepare campaign-specific content for campaigns to which they are explicitly assigned via `CampaignAssignment`. | Adheres strictly to persona boundary and operational separation of duties. |

## C. Deferred — deliberately not decided here
- Hosting provider and exact free-tier deployment topology: verify current limits before selecting.
- Real communication providers/credentials and production sending: outside simulated initial phase.
- Exact LLM/translation model vendors and API keys: choose when implementing M2 and evaluate free/available options.
- Exact Indian language list and model selection: align to project evaluation and available model support during M2.
- Detailed retention periods, legal jurisdiction and organization-specific compliance policy: require owner/business/legal input.
- Production retry backoff and rate limits: initial default above, tune with integration/load tests.

## D. Supersession rule
If the owner changes an approved decision, update this register and all affected diagrams/contracts in the same task. Do not leave conflicting copies in the project.
