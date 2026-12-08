# Infosys Project — Antigravity Handoff

**Project:** AI-Powered Multilingual Public Awareness and Mass Communication Platform  
**Handoff version:** 1.0  
**Purpose:** Establish one durable source of truth for Antigravity and start the frontend foundation without losing approved project context.

## Read in this order
1. `00_START_HERE/PROJECT_CONTEXT.md` — project purpose, scope, milestones, constraints.
2. `07_DECISION_REGISTER/DECISION_REGISTER.md` — approved decisions and finalized implementation defaults.
3. `02_ARCHITECTURE/SYSTEM_ARCHITECTURE.md` — component boundaries and runtime flows.
4. `03_UML/` — Mermaid diagrams for use cases, components, sequences, class model and ERD.
5. `04_API_CONTRACTS/API_CONTRACT_BASELINE.md` — API conventions and initial frontend-facing contract.
6. `05_FRONTEND/FRONTEND_FOUNDATION_PLAN.md` — what to build first.
7. `06_ANTIGRAVITY_PROMPTS/` — copy/paste prompts in execution order.

## Non-negotiable working rules
- Treat this handoff as the current project baseline. Read it before making changes.
- Do not add product features or milestones outside the official four milestones.
- Do not silently change the approved stack or architecture.
- Preserve the distinction between **approved** decisions and **finalized defaults** in the decision register.
- If a requirement is ambiguous, prefer the smallest implementation that satisfies the source requirements. Record the assumption.
- Do not redesign the architecture without documenting the impact and asking the project owner.
- Keep documentation current when implementation changes a contract or model.
- Work in small, reviewable feature branches; do not make broad unrelated changes in one task.
- Never claim an integration is live when it is simulated.

## Frontend start point
Start with the frontend scaffold, routing, typed API client, authentication flows, protected routes, role-aware navigation and dashboard shells. Use the API contract in this package. If the backend endpoints are not yet implemented, build against a clearly isolated development mock adapter; do not fake successful production authentication.

## Visual design
The owner has not approved a visual theme, brand palette, typography system, or visual reference. Do not invent a distinctive visual identity. Start with functional layout structure and restrained neutral component defaults; keep design tokens centralized and easy to replace after owner review.
