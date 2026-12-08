# Component Diagram

```mermaid
flowchart TB
  subgraph Client[React + TypeScript + Vite]
    StaffUI[Staff Workspace]
    RecipientUI[Recipient Portal]
    APIClient[Axios API Client]
    StaffUI --> APIClient
    RecipientUI --> APIClient
  end
  subgraph Django[Django + DRF Application]
    Auth[Identity / Membership / RBAC]
    Audience[Audience / Segments]
    Campaign[Campaign / Templates / Content]
    Channel[Channels / Subscriptions]
    AITask[AI Task Management]
    Distribution[Distribution Orchestration]
    Feedback[Engagement / Feedback / Analytics]
    REST[Versioned REST API]
    REST --> Auth
    REST --> Audience
    REST --> Campaign
    REST --> Channel
    REST --> AITask
    REST --> Distribution
    REST --> Feedback
  end
  DB[(PostgreSQL)]
  Redis[(Redis Broker)]
  Celery[Celery Workers]
  AI[FastAPI AI Service]
  Adapters[Simulated Communication Adapters]
  APIClient --> REST
  Auth --> DB
  Audience --> DB
  Campaign --> DB
  Channel --> DB
  AITask --> DB
  Distribution --> DB
  Feedback --> DB
  AITask --> Redis
  Redis --> Celery
  Celery --> AI
  Celery --> Django
  Distribution --> Adapters
  Adapters --> DB
```

Boundary rule: only Django owns application persistence. FastAPI is stateless with respect to the platform database. Celery workers use Django application logic to update persistent records.
