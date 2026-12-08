# System Architecture Baseline

## Architecture decision
**Django + Django REST Framework** is the primary application backend. **FastAPI** is a dedicated AI processing service. Django owns PostgreSQL application data and all persistence decisions. FastAPI does not connect directly to the application database.

## Technology baseline

| Layer | Selected technology | Rationale / boundary |
|---|---|---|
| Frontend | React + TypeScript + Vite | SPA and typed application structure |
| UI components | Material UI | Use as the single component/styling system for the initial implementation; do not also introduce Tailwind for overlapping component styling. |
| Routing | React Router | Route and protected-route structure |
| Client state | Redux Toolkit | Shared session, organization context and application state; local component state stays local |
| HTTP | Axios | Centralized API client/interceptors |
| Forms | React Hook Form + Zod | Form state and schema validation |
| Icons | Lucide React | Consistent icon library |
| Charts | Recharts | Analytics visualization |
| Backend | Python, Django, DRF, Django ORM | Primary domain/API backend |
| Auth | Simple JWT | Staff and recipient JWT sessions with distinct authorization policies |
| Filtering/docs | django-filter, drf-spectacular | API filtering and OpenAPI schema |
| Async | Celery + Redis | Celery executes tasks; Redis is broker. Their responsibilities are distinct. |
| AI service | FastAPI | Generation, translation, personalization, content validation and sentiment tasks |
| Database | PostgreSQL | System of record, shared schema with tenant isolation enforced by Django |
| Local environment | Docker Compose | Reproducible local development |
| Testing | pytest, Django TestCase, Vitest, React Testing Library, Playwright, Postman | Unit, integration, UI and E2E coverage |

The stack above resolves overlapping suggestions in `Reference.xlsx`: Material UI is selected as the UI system rather than combining it with Tailwind. Django/DRF is the application backend; FastAPI is not a second general-purpose backend. Redis is the broker; Celery is the worker/task framework.

## Logical components
1. **React application:** staff workspace and recipient portal; separate route layouts and authorization policies.
2. **Django API:** identity, organizations, memberships, audience, segments, campaigns, templates, channels, subscriptions, AI task records, distribution orchestration, feedback and analytics.
3. **PostgreSQL:** authoritative persistence. All tenant-scoped reads/writes must be organization-scoped in Django querysets and service methods.
4. **Celery workers:** consume jobs from Redis; call Django application services and the FastAPI service as appropriate; update task/distribution state through Django-owned application logic.
5. **Redis:** Celery broker and transient coordination only. Do not use Redis as the durable source of business records.
6. **FastAPI AI service:** stateless processing boundary; receives authenticated task payloads and returns structured results. It does not query PostgreSQL.
7. **Communication adapter layer:** initially simulated adapters for Email, SMS, WhatsApp, Push and Web Broadcast. Keep provider-specific code behind a common interface so later provider integration does not rewrite campaigns.

## Async AI lifecycle
1. Django validates request and authorization.
2. Django creates an `AITask` record in PostgreSQL with status `Queued` before queue submission.
3. Django enqueues task ID in Celery via Redis.
4. Celery worker claims task, marks it `Processing` through Django-owned logic, and calls FastAPI using a short-lived internal service token.
5. FastAPI processes and returns structured output; it does not persist application data.
6. Worker stores result/status through Django application logic. Status becomes `Completed` or `Failed`.
7. Automatic retries apply only to temporary errors, with a bounded retry policy. Retry metadata is separate from the four main statuses.
8. Idempotency keys / task execution guards prevent duplicate processing.
9. Frontend polling displays a simple processing state and then final result; detailed retry state remains internal.

## Tenant and identity boundaries
- `Organization` is the tenant root.
- `StaffUser` is a platform identity; `OrganizationMembership` binds staff to an organization and role.
- Staff can act only within an active membership's organization context.
- `Recipient` is a global platform identity, not an organization-owned record.
- `AudienceRecord` is organization-owned and may optionally link to one global recipient.
- Maximum one `AudienceRecord` per `(organization, recipient)`.
- CSV import may link an audience record to an existing recipient when normalized email matches. Keep email matching deterministic and auditable; do not merge global accounts automatically.
- Django enforces tenant scoping at query/service/permission layers; never rely on frontend hiding alone.

## Channel model
One unified `Channel` entity with a discriminator:
- `PUBLISHING`: organization-owned publishing channel; `organization_id` required; can be public or private; recipients may subscribe.
- `DELIVERY_MEDIUM`: platform-defined delivery medium; `organization_id` null; cannot be subscribed to; used to deliver Email/SMS/WhatsApp/Push/Web Broadcast messages.

A campaign may use publishing channels, direct delivery media, or both. Campaign delivery media are not required to be attached to a publishing channel. Django validates the type and ownership rules for association records.

## Initial communication behavior
All outbound communications are simulated. The application records scheduled jobs, recipient-level delivery outcomes, attempts and engagement events. A simulated adapter must be visibly identified as simulated in admin/configuration and documentation. Do not send real messages.

## Deployment
Docker-first development; provider-neutral deployment design. Free-tier compatibility must be checked against current provider limits before deployment selection. Do not assume EC2/S3/CloudWatch or any paid service. Deployment provider and topology remain deferred.
