# Decision Register — LingoCast

Status labels: **APPROVED** = explicitly selected by project owner; **FINALIZED DEFAULT** = agreed implementation default; **DEFERRED** = intentionally undecided.

## A. Existing approved decisions
- Exactly four official Infosys milestones; no fifth milestone.
- Multi-organization model with organization-scoped data and permissions.
- Personas: Organization Administrator, Campaign Manager, Communication Specialist/Team, Registered Recipient.
- Staff and recipient identities remain separate.
- Django + DRF is the primary application backend; FastAPI is the dedicated stateless AI service.
- Django exclusively owns PostgreSQL application persistence; FastAPI has no direct database access.
- Celery + Redis for asynchronous processing.
- Django creates the AI task record before enqueueing; workers call FastAPI; Django persists the result.
- AI task statuses: `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`; retry metadata separate.
- Retries only for temporary errors and bounded.
- Internal service authentication uses short-lived internal service tokens / configured internal service key as implemented; never expose credentials.
- Frontend task updates use polling.
- Duplicate execution must be idempotent/protected.
- REST/JSON API under `/api/v1/`.
- React 19, TypeScript, Vite 6, Material UI only; preserve current design and palette.
- Docker Compose for local development.
- No unrelated features, no Milestone 3 distribution work during Milestone 2.
- `CampaignContent` is an independent snapshot and must not have a source-template foreign key.
- Product brand LingoCast; official academic title remains unchanged.

## B. Milestone 2 AI decisions — APPROVED
| Area | Decision |
|---|---|
| LLM provider | Google Gemini API |
| Selected model | `gemini-3.8-flash`; verify availability; no silent substitution |
| Gemini secret | `GEMINI_API_KEY` in local `ai_service/.env`; excluded from Git |
| Translation provider | Google Cloud Translation |
| Translation engine | Standard Neural Machine Translation (NMT) |
| Google Cloud project | `lingocast-516015` |
| Translation abstraction | Provider-independent `TranslationProviderInterface` |
| Initial language catalog | en, hi, bn, mr, te, ta, kn, ml, gu, pa, or, as |
| Internal AI service | Stateless FastAPI; no direct database access |
| Async execution | Celery + Redis |
| Task state ownership | Django |
| UI task updates | Polling |

## C. Cost and security safeguards — APPROVED REQUIREMENTS
- No paid infrastructure/services without explicit owner approval.
- No secrets in chat, prompts, source control, screenshots or logs.
- Live API calls must be configurable and safe when credentials are absent.
- Enforce request/character limits and bounded retry/timeouts.
- Avoid duplicate billable operations through idempotency/deduplication.
- Cache translation results.
- Cost accounting, cache and deduplication must use shared persistent/atomic mechanisms before multi-instance production use; in-memory-only state is insufficient for distributed deployment.
- Temporary trial credits must not be described as permanent free usage.

## D. Deployment — DEFERRED
- Deployment is not part of Milestone 2.
- The original 100%-Vercel preference is no longer a requirement.
- A hybrid topology is acceptable if easier, cheaper and more reliable.
- Hosting provider, database host, Redis host, worker hosting and topology are undecided.
- Keep M2 portable and configurable; do not implement deployment infrastructure or platform-specific adapters prematurely.
- Revisit current official pricing/limits and obtain owner approval before deployment decisions or paid services.

## E. Previously deferred decisions now superseded
Earlier versions of this register described the LLM provider/model, translation vendor and language list as undecided. Those entries are superseded by section B above.

## F. Supersession rule
If the owner changes an approved decision, update this register and all affected contracts/context documents in the same task. Do not leave conflicting copies.
