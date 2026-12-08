# API Contract Baseline

## Conventions
- Base path: `/api/v1/`
- REST resources; JSON request/response bodies.
- UUID identifiers; ISO-8601 timestamps with timezone offsets.
- JWT bearer authentication for staff and recipients, with separate permission policies. Internal service-to-service calls use short-lived service tokens.
- Tenant context is derived from an authenticated staff membership and an explicit active organization selection/header. The backend validates membership; never trust a client-supplied organization ID by itself.
- Standard pagination: `{ "count": n, "next": url|null, "previous": url|null, "results": [] }`.
- List endpoints support documented `search`, `ordering`, filters and pagination where relevant.
- Validation errors use field-keyed details; general errors include a stable `code` and human-readable `detail`.
- OpenAPI generated through drf-spectacular.

## Authentication endpoints — frontend foundation

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/token/` | Staff or recipient login; returns access/refresh JWT and actor type |
| POST | `/auth/token/refresh/` | Refresh access token |
| POST | `/auth/token/verify/` | Verify token |
| POST | `/auth/logout/` | Revoke refresh token if blacklist support is enabled; clear client session regardless |
| POST | `/auth/register/` | Recipient registration (staff accounts are provisioned by organization admin) |
| GET | `/me/` | Current identity, actor type, memberships or recipient profile, permissions |
| PATCH | `/me/` | Update permitted profile fields |
| GET | `/organizations/mine/` | Organizations available to current staff user |
| POST | `/organizations/active/` | Select active organization after server-side membership validation |

### Login response shape (baseline)
```json
{
  "access": "<jwt>",
  "refresh": "<jwt>",
  "actor_type": "staff",
  "user": { "id": "uuid", "email": "user@example.org", "full_name": "Example User" },
  "memberships": [
    { "organization_id": "uuid", "organization_name": "Example Org", "role": "ORG_ADMIN", "status": "ACTIVE" }
  ]
}
```
For recipient accounts, `actor_type` is `recipient`; recipient profile is returned and memberships are omitted. This is an initial contract proposal to implement consistently in backend and frontend.

## Resource endpoints — planned surface

| Resource | Endpoints (illustrative baseline) |
|---|---|
| Staff users | `GET/POST /organizations/{org_id}/staff/`, `GET/PATCH /staff/{id}/`, `PATCH /memberships/{id}/` |
| Audience | `GET/POST /audience/`, `GET/PATCH /audience/{id}/`, `POST /audience/import/`, `PATCH /audience/{id}/status/` |
| Segments | `GET/POST /segments/`, `GET/PATCH/DELETE /segments/{id}/`, `POST /segments/preview/` |
| Campaigns | `GET/POST /campaigns/`, `GET/PATCH /campaigns/{id}/`, `POST /campaigns/{id}/submit/`, `POST /campaigns/{id}/approve/`, `POST /campaigns/{id}/reject/` |
| Templates | `GET/POST /templates/`, `GET/PATCH /templates/{id}/`, `POST /templates/{id}/preview/` |
| Campaign content | `GET/POST /campaigns/{id}/contents/`, `PATCH /campaigns/{id}/contents/{content_id}/` |
| Channels | `GET /channels/`, `GET/POST /channels/publishing/`, `GET/POST /recipient/channels/`, `POST /recipient/subscriptions/`, `POST /recipient/invitations/accept/` |
| AI tasks | `POST /ai/tasks/`, `GET /ai/tasks/{id}/` |
| Distribution | `POST /campaigns/{id}/distributions/`, `GET /distributions/{id}/`, `GET /distributions/{id}/deliveries/` |
| Engagement/feedback | `POST /recipient/feedback/`, `GET /campaigns/{id}/engagement/`, `GET /campaigns/{id}/analytics/` |

The exact request/response schemas for domain endpoints are to be expanded alongside implementation. Do not build speculative endpoints beyond the listed official scope.

## Permission baseline
- Organization Admin: full organization-scoped management, staff/membership administration, campaign approval and operational oversight.
- Campaign Manager: manage audience, segments, campaigns, campaign content and distribution within assigned organization; submit campaign for approval.
- Communication Specialist: manage templates and prepare/edit content only for campaigns assigned to them; cannot manage staff or tenant settings.
- Recipient: manage own recipient profile, discover allowed channels, subscribe/unsubscribe, view communications addressed to them and submit campaign feedback.

## Status enums — baseline
- AI task: `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED` (retry metadata separate).
- Campaign: `DRAFT`, `IN_REVIEW`, `APPROVED`, `SCHEDULED`, `RUNNING`, `COMPLETED`, `REJECTED`, `CANCELLED`.
- Distribution job: `QUEUED`, `SCHEDULED`, `PROCESSING`, `COMPLETED`, `PARTIALLY_FAILED`, `FAILED`, `CANCELLED`.
- Delivery record/attempt: `QUEUED`, `PROCESSING`, `DELIVERED`, `FAILED`, `CANCELLED`.
- Subscription: `ACTIVE`, `UNSUBSCRIBED`, `PENDING`.

## Security notes
- Never store access tokens in localStorage. Prefer in-memory access token and secure, HttpOnly refresh cookie where deployment/CORS configuration permits; otherwise document the chosen secure alternative before implementation.
- Backend permission checks are authoritative. Frontend role-aware navigation is usability, not security.
- Do not expose private channel names in directory responses without discovery permission.
- Do not log raw passwords, JWTs, private content, or recipient PII unnecessarily.
