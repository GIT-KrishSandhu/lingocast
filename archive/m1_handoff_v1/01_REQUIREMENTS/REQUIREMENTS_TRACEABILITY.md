# Requirements Traceability

This mapping keeps implementation tied to the official four milestones. The detailed Day 1–5 tasks below are from the Milestone-1 worksheet; the PDF provides the official milestone-level requirements for Milestones 2–4.

| ID | Official requirement | Planned system area | Milestone |
|---|---|---|---|
| R1 | User registration, authentication and role-based access | Identity, memberships, JWT, permissions, protected UI | M1 |
| R2 | Admin user management | Organization staff and membership administration | M1 |
| R3 | Audience create/view/edit/manage | Audience records and CRUD UI | M1 |
| R4 | Audience search, pagination, filters | Audience list API and UI | M1 |
| R5 | CSV import, validation, duplicate prevention | Import workflow and validation report | M1 |
| R6 | Audience segmentation by demographics, geography, language, occupation, hierarchy and engagement where available | Saved segment criteria and evaluator | M1/M3 |
| R7 | Campaign title, description, type, objectives, audience, start/end dates, status | Campaign management | M1 |
| R8 | Awareness, emergency, educational and organizational campaign categories | Campaign type/category values | M1 |
| R9 | Reusable templates with category, subject, content, language, placeholders and preview | Template library and campaign content copy | M1 |
| R10 | LLM generation | AI service | M2 |
| R11 | Major Indian-language translation / Indic NLP | AI service | M2 |
| R12 | Audience-specific personalization | AI service | M2 |
| R13 | Sentiment-aware content optimization | AI service | M2 |
| R14 | Content quality and compliance validation | AI service | M2 |
| R15 | FastAPI services for generation, translation and personalization | AI service API | M2 |
| R16 | Email, SMS, WhatsApp, Push, Web Broadcast | Unified Channel catalogue and delivery adapters | M3 |
| R17 | Scheduling and automated delivery | Distribution jobs and worker | M3 |
| R18 | Delivery status, failures and retries | Delivery records and attempts | M3 |
| R19 | Opens, clicks, responses and participation | Engagement events | M3 |
| R20 | Feedback processing and sentiment analysis | Feedback and AI analysis | M3 |
| R21 | Dashboards for performance, engagement, reach and language analytics | Analytics API and dashboards | M3 |
| R22 | End-to-end integration and compatibility testing | Integration test suite | M4 |
| R23 | Load/stress testing for thousands of recipients | Performance test plan | M4 |
| R24 | Security testing: auth, APIs, privacy and RBAC | Security test plan | M4 |
| R25 | UX refinement and mobile responsiveness | UX QA | M4 |
| R26 | Architecture, workflow, API, deployment, analytics and limitations documentation | Project docs | M4 |
| R27 | Final presentation and full platform demonstration | Final demo | M4 |

## Milestone 1 worksheet task breakdown
1. Project initialization and environment setup: centralized repository, frontend/backend structure, DB connection, environment variables, initial layout/navigation/dashboard, API connectivity and setup docs.
2. Authentication, registration and RBAC: registration/login, secure authentication, profiles, admin user management, roles, protected pages, role navigation, validation and complete auth tests.
3. Audience management: required profile fields (full name, email, phone, age, gender, occupation, preferred language, state, district, city), CRUD, search, pagination, filters, CSV import, validation, duplicate prevention, activate/deactivate.
4. Segmentation and campaign planning: combine conditions, display matching count, save/manage segments, campaign fields and statuses, campaign-to-segment association.
5. Templates, integration and testing: template name/category/subject/content/language, placeholders, preview, campaign association, integrate M1 modules and demonstrate workflow.

## Acceptance baseline for the first frontend increment
- Staff can log in and log out through the agreed backend contract.
- Invalid credentials and expired/invalid sessions are handled safely.
- Protected routes require authentication.
- Organization context is explicit; no cross-organization data is shown.
- Navigation and dashboard entry points are role-aware.
- Recipient portal is a distinct experience from staff workspace, even if it shares the frontend application.
- Loading, empty, validation and API error states exist; no dead-end buttons presented as working features.
