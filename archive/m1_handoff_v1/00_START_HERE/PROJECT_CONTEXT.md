# Project Context — Source of Truth

## Project statement
Build an AI-powered multilingual public awareness and mass communication platform for government departments, educational institutions, healthcare agencies, NGOs and large organizations. It supports creating, translating, personalizing, distributing and monitoring announcements, awareness campaigns, emergency alerts, policy updates and public-service information across email, SMS, WhatsApp, mobile notifications, websites and social media.

The project source identifies LLMs, NLP-based audience segmentation, multilingual translation and sentiment analysis as enabling capabilities, with support for major Indian languages.

## Official milestones — exactly four
1. **Audience Management & Campaign Planning** (Weeks 1–2): audience database, registration/authentication/RBAC, segmentation, campaign creation and reusable templates/content libraries.
2. **AI Content Generation & Multilingual Communication Engine** (Weeks 3–4): LLM content generation, Indian-language translation, personalization, sentiment-aware optimization, quality/compliance validation and FastAPI services.
3. **Multi-Channel Distribution & Engagement Analytics Platform** (Weeks 5–6): Email, SMS, WhatsApp Business API, Push and Web Broadcast; scheduling, delivery status/failures/retries, engagement metrics, feedback/sentiment and dashboards.
4. **System Integration, Testing & Project Finalization** (Weeks 7–8): end-to-end, load/stress and security testing; UX refinement; architecture/workflow/API/deployment/analytics documentation; final presentation and demo.

No fifth milestone is permitted. Engineering subtasks must trace to one of these four milestones.

## Official end-to-end workflow
Campaign creation → audience selection and segmentation → AI content generation → multilingual translation and personalization → communication channel selection → automated distribution → engagement tracking and feedback → analytics and campaign performance dashboard.

## User personas
- **Organization Administrator:** full authority within their own organization; no cross-organization access.
- **Campaign Manager:** creates and manages campaigns.
- **Communication Specialist / Communication Team:** manages reusable templates and prepares content within assigned campaigns.
- **Registered Recipient:** external global account; logs in to the recipient portal, discovers/subscribes to eligible publishing channels and receives relevant communication. Feedback and engagement remain within official requirements.

## Multi-organization model
- Multiple independent organizations share one platform.
- Staff users are associated with organizations through memberships.
- A staff user may have memberships in more than one organization, but each membership and its role are organization-scoped.
- A recipient has one global platform identity and can subscribe to publishing channels across organizations.
- Audience records are owned by one organization and isolated by tenant scope.

## Development constraints
- Initial communication sending is **simulated**. Simulate delivery success, failure, retry, scheduling and tracking. Keep provider adapters modular for later real integrations.
- Strictly free-tier deployment. No paid AWS infrastructure is required or assumed. Hosting provider is intentionally not selected in this handoff.
- Docker-based local development.
- Antigravity is the development environment.
- Branch-per-task/feature, small increments, test and document each change.
- No implementation has been started as of this handoff.

## Scope guard
Do not add forums, social feeds, chat, payment, billing, advanced workflow engines, external identity providers, or other unrequested products. Social media APIs are named as potential communication channels in the project source, but initial integration behavior remains simulated unless an approved implementation task says otherwise.

## Source files included in the original project context
- `AI-Powered Multilingual Public Awareness and Mass Communication Platform.pdf` — official project statement, four modules, week-wise requirements and workflow.
- `Reference.xlsx` — suggested stack and detailed Milestone 1 tasks.
- `Plan Full Stack App.txt` — previous project master context and baseline constraints.

The source files are copied into `source_material/` at the root of the ZIP for traceability.
