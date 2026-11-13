# Next Steps — LingoCast

## Current Stage: Stage 4 — Campaign Planning & Approvals (Full Stack)
Prompt: `06_ANTIGRAVITY_PROMPTS/06_CAMPAIGN_PLANNING_PROMPT.md`

### Implementation Steps
1. **Backend Models (`backend/apps/campaigns/models.py`):**
   - Create `Campaign` model:
     - `id (UUID PK)`
     - `organization (FK Organization)`
     - `title (CharField)`
     - `description (TextField)`
     - `campaign_type (CharField)`: Choices `AWARENESS`, `EMERGENCY`, `EDUCATIONAL`, `ORGANIZATIONAL`.
     - `objectives (TextField)`
     - `starts_at (DateTimeField null)`
     - `ends_at (DateTimeField null)`
     - `status (CharField)`: `DRAFT`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `SCHEDULED`, `RUNNING`, `COMPLETED`, `CANCELLED` (Default: `DRAFT`).
     - `created_by_membership (FK OrganizationMembership)`
     - `approved_by_membership (FK OrganizationMembership null)`
     - `rejection_reason (TextField blank)`
     - `created_at`, `updated_at`.
   - Create `CampaignSegment` (through table linking `Campaign` to `AudienceSegment`):
     - Validates both belong to the exact same organization.
   - Create `CampaignAssignment` (links `Campaign` to assigned `OrganizationMembership` e.g. Communication Specialists).
2. **Backend Lifecycle & APIs (`backend/apps/campaigns/views.py`):**
   - CRUD endpoints:
     - `GET/POST /api/v1/campaigns/` (list/create, search, filters by status, type, dates).
     - `GET/PATCH/DELETE /api/v1/campaigns/<id>/`.
   - Lifecycle transition actions:
     - `POST /api/v1/campaigns/<id>/submit/`: Transitions `DRAFT` or `REJECTED` -> `IN_REVIEW`.
     - `POST /api/v1/campaigns/<id>/approve/`: Org Admin only, transitions `IN_REVIEW` -> `APPROVED`.
     - `POST /api/v1/campaigns/<id>/reject/`: Org Admin only, requires `reason`, transitions `IN_REVIEW` -> `REJECTED`.
   - Specialist assignment actions:
     - Assign / unassign Communication Specialists to campaigns.
3. **Frontend Campaign Planning UI (`frontend/src/features/campaigns/`):**
   - Replace `CampaignsShell` with `CampaignManagement.tsx`:
     - List/Card view of campaigns with status chip, category badge, date range, assigned segments.
     - Create/Edit dialog with title, type, objectives, date inputs, and segment selector.
     - Campaign detail view with lifecycle actions:
       - "Submit for Approval" button for Campaign Managers when in `DRAFT`.
       - "Approve Campaign" and "Reject Campaign" modal for Org Admins when in `IN_REVIEW`.
       - Assign specialist selector.
4. **Testing:**
   - Pytest tests for campaign CRUD, status transition state machine, permissions (Org Admin approval vs Campaign Manager submit), segment organization validation, and tenant isolation.
   - Vitest frontend tests for campaign listing, creation, and approval actions.
