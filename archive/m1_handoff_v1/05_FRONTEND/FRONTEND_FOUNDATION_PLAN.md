# Frontend Foundation Plan — Start Here

## Goal of first frontend increment
Deliver a working application shell and authentication foundation, not the entire platform. Keep the code structure ready for the four official milestones.

## Initial routes

| Route | Access | Purpose |
|---|---|---|
| `/login` | Public | Staff and recipient sign-in entry; actor type handled explicitly |
| `/register` | Public | Recipient registration only |
| `/app` | Staff authenticated | Staff workspace shell; redirects based on role |
| `/app/dashboard` | Staff authenticated | Role-aware dashboard landing page |
| `/app/audience` | Admin / Campaign Manager | Audience management entry |
| `/app/segments` | Admin / Campaign Manager | Segment management entry |
| `/app/campaigns` | Admin / Campaign Manager | Campaign management entry |
| `/app/templates` | Admin / Communication Specialist; read/use for Campaign Manager as appropriate | Template library entry |
| `/app/team` | Organization Admin | Staff and membership management |
| `/portal` | Recipient authenticated | Recipient portal shell |
| `/portal/channels` | Recipient authenticated | Discover and manage publishing-channel subscriptions |
| `/portal/communications` | Recipient authenticated | View recipient communications |
| `/portal/profile` | Recipient authenticated | Recipient profile |

Use route guards and a centralized permission map. A direct URL must not bypass backend authorization.

## Suggested frontend structure
```text
frontend/
  src/
    app/                 # store, router, providers
    api/                 # axios instance, auth and resource clients, types
    components/          # shared UI components
    features/
      auth/
      dashboard/
      organizations/
      audience/
      segments/
      campaigns/
      templates/
      recipient-portal/
    layouts/             # staff and recipient layouts
    permissions/         # role/permission helpers
    theme/               # centralized neutral tokens; owner theme pending
    types/
    utils/
```

## Frontend engineering rules
- TypeScript strict mode.
- React functional components and feature-based organization.
- Material UI is the single UI component/styling system for this baseline; do not add Tailwind in parallel.
- Use React Router, Redux Toolkit, Axios, React Hook Form, Zod and Lucide React.
- Use Axios interceptors in one place; do not scatter token/header logic across components.
- Keep staff and recipient sessions/authorization contexts distinct (`actor_type`).
- Support organization switching only among memberships returned by the backend.
- Do not infer role permissions from labels in components; use a centralized permission map matching backend rules.
- Provide loading, empty, error, validation and unauthorized states.
- Use accessible labels, keyboard focus, semantic controls and responsive layouts.
- Avoid hardcoded demo credentials or pretending API calls succeeded.
- Use an isolated mock adapter only when backend endpoints are unavailable in local development; mock mode must be explicit and disabled by default outside development.

## First implementation sequence
1. Inspect repository and source tree; report existing files before modifying.
2. Scaffold React + TypeScript + Vite only if no existing frontend exists.
3. Add dependencies from the approved stack; avoid unapproved libraries.
4. Add app providers, router, Redux store and Axios API client.
5. Implement auth API types and session state.
6. Implement login, recipient registration, logout, refresh/session recovery and `/me` loading.
7. Implement staff/recipient route guards and organization selection.
8. Implement staff layout and recipient portal layout with neutral defaults.
9. Add role-aware navigation and empty dashboard shells for each persona.
10. Add tests for auth state, protected routes, role navigation and API error states.

## Theme is deliberately not selected
Owner has not supplied a design direction. Do not create a branded palette, logo, visual metaphor, typography system or bespoke design language. Use accessible neutral defaults from the selected component library and keep tokens centralized so the owner can approve the design later without rewriting features.
