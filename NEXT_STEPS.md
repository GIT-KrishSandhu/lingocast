# Next Steps — LingoCast

## Current Stage: Stage 1 — Backend Foundation, Database, Authentication & Staff Management
Prompt: `06_ANTIGRAVITY_PROMPTS/03_BACKEND_FOUNDATION_AUTH_PROMPT.md`

### Implementation Steps
1. **Initialize Django Backend:**
   - Create `backend/` directory with Python Django application structure (`config` and `apps/authentication`, `apps/organizations`, etc.).
   - Configure dependencies: `django`, `djangorestframework`, `djangorestframework-simplejwt`, `django-filter`, `django-cors-headers`, `drf-spectacular`, `psycopg2-binary`.
   - Setup `docker-compose.yml` for PostgreSQL and development execution.
2. **Core Data Models (PostgreSQL):**
   - `Organization`: `id (UUID)`, `name`, `slug (unique)`, `status`.
   - `StaffUser`: Custom Django user model using normalized `email` as `USERNAME_FIELD`, `full_name`, `is_active`, `is_staff`.
   - `OrganizationMembership`: `organization (FK)`, `staff_user (FK)`, `role (ORG_ADMIN, CAMPAIGN_MANAGER, COMMUNICATION_SPECIALIST)`, `status (ACTIVE, INACTIVE, SUSPENDED)`. Enforce unique `(organization, staff_user)`.
   - `Recipient`: Global recipient identity with normalized `email (unique)`, `phone`, `full_name`, `preferred_language`, `is_active`.
3. **API Implementation (`/api/v1/`):**
   - `POST /api/v1/auth/token/`: Dual staff/recipient login returning JWT access/refresh tokens and actor-specific profile/memberships.
   - `POST /api/v1/auth/token/refresh/`: JWT access token refresh.
   - `POST /api/v1/auth/logout/`: Session invalidation and token blacklisting.
   - `POST /api/v1/auth/register/`: Public recipient registration.
   - `GET/PATCH /api/v1/me/`: Current authenticated profile and active organization context.
   - `GET /api/v1/organizations/mine/`: List of organizations current staff belongs to.
   - `POST /api/v1/organizations/active/`: Server-side validated active organization selection.
   - Admin Staff Management: `GET /api/v1/organizations/{org_id}/staff/`, `POST /api/v1/organizations/{org_id}/staff/` (provision staff user and membership role).
4. **Authoritative Authorization & Multi-Tenancy:**
   - Custom DRF permission and authentication classes enforcing organization-level tenant isolation.
   - Server-side role enforcement (only Org Admin can provision staff; staff cannot access recipient endpoints; recipients cannot access staff endpoints).
5. **Testing & Integration:**
   - Backend pytest/Django test suite verifying login, registration, tenant scoping, and membership validation.
   - Connect frontend (`frontend/src/api/client.ts`) to live Django API via `VITE_API_BASE_URL=http://localhost:8000/api/v1`.
