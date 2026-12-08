# Antigravity Task 01 — Frontend Foundation and Authentication Shell

Read the complete handoff first, especially the master context, decision register, API contract baseline and frontend foundation plan.

## Objective
Build the initial React frontend foundation with functional authentication integration and role-aware application shells. Do not implement all audience/campaign functionality yet.

## Traceability
- M1: project initialization/environment setup.
- M1: user registration, authentication, role-based access, protected pages and role-specific navigation.
- Persona model: Organization Administrator, Campaign Manager, Communication Specialist, Registered Recipient.

## Stack
React, TypeScript, Vite, Material UI, React Router, Redux Toolkit, Axios, React Hook Form, Zod, Lucide React. Do not introduce Tailwind or another component framework.

## Required work
1. Inspect the repository and identify existing frontend code. Preserve useful existing work.
2. Create/complete feature-oriented frontend structure described in `05_FRONTEND/FRONTEND_FOUNDATION_PLAN.md`.
3. Configure app providers, routing, Redux store, typed Axios client and centralized API error handling.
4. Implement staff and recipient authentication states separately using `actor_type`.
5. Implement login, recipient registration, logout, refresh/session recovery and current-user bootstrap using the API contract.
6. Implement organization selection for staff with multiple memberships; backend validates selection.
7. Implement protected route guards and centralized permission mapping.
8. Create distinct staff workspace and recipient portal layouts.
9. Create role-aware navigation and functional empty dashboard shells for all four personas.
10. Implement loading, empty, validation, unauthorized and API error states.
11. Add tests for authentication state, route protection, role navigation, organization context and failed API calls.

## Constraints
- No fake production authentication. If backend is not ready, use a clearly isolated development-only mock adapter, off by default.
- Do not create audience/campaign feature pages beyond route placeholders and navigation shells in this task.
- Do not invent a theme, brand, logo, color palette or typography. Use neutral accessible Material UI defaults and centralized theme tokens pending owner approval.
- Do not make real communication API calls.
- Do not add new product features.

## Acceptance criteria
- `npm run dev` starts the frontend.
- TypeScript build/typecheck succeeds.
- Staff and recipient sessions are not conflated.
- Protected routes redirect unauthenticated users to login.
- Recipient cannot access staff routes; staff cannot access recipient-only routes unless an explicit later requirement allows it.
- Role-aware navigation matches the decision register.
- Organization switching is restricted to memberships returned by the backend.
- Auth errors and expired sessions are handled without infinite refresh loops.
- Tests cover the above behavior.
- Final response lists changed files, commands/tests and results, unresolved backend dependencies, and any deviation from this handoff.
