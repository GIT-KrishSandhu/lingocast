# Next Steps — LingoCast

## Current Stage: Stage 5 — Reusable Communication Templates (Full Stack)
Prompt: `06_ANTIGRAVITY_PROMPTS/07_TEMPLATES_PROMPT.md`

### Implementation Steps
1. **Backend Models (`backend/apps/templates/models.py`):**
   - Create `CommunicationTemplate` model:
     - `id (UUID PK)`
     - `organization (FK Organization)`
     - `name (CharField)`
     - `description (TextField blank)`
     - `category (CharField)`: choices matching campaign categories (`AWARENESS`, `EMERGENCY`, `EDUCATIONAL`, `ORGANIZATIONAL`).
     - `channel_types (JSONField or Array)`: allowed channels (Email, SMS, WhatsApp, Web, Push).
     - `subject (CharField blank)`
     - `body_template (TextField)`: template text with placeholders (e.g. `{{ recipient_name }}`, `{{ organization_name }}`, `{{ campaign_title }}`).
     - `placeholders (JSONField)`: extracted or validated list of required/optional dynamic variables.
     - `created_by (FK StaffUser)`
     - `created_at`, `updated_at`.
   - Tenant scoping: unique constraint on `(organization, name)`.
2. **Backend APIs (`backend/apps/templates/views.py`):**
   - Endpoints:
     - `GET/POST /api/v1/templates/`
     - `GET/PATCH/DELETE /api/v1/templates/<id>/`
     - `POST /api/v1/templates/<id>/render-preview/`: accepts test context data and renders the interpolated template text.
   - Permissions:
     - All staff roles (`ORG_ADMIN`, `CAMPAIGN_MANAGER`, `COMMUNICATION_SPECIALIST`) can view and manage templates.
3. **Frontend Template Management UI (`frontend/src/features/templates/`):**
   - Replace `TemplatesShell` with `TemplateManagement.tsx`.
   - Grid / card display of communication templates categorized by type and channel.
   - Template editor with placeholder chips and live preview tab.
4. **Testing:**
   - Pytest tests for template validation, placeholder rendering, permissions, and tenant isolation.
   - Vitest frontend tests for template listing and editing.
