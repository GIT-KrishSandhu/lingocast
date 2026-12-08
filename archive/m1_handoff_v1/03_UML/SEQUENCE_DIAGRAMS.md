# Sequence Diagrams

## Staff login and organization context
```mermaid
sequenceDiagram
  actor Staff
  participant UI as React Staff UI
  participant API as Django REST API
  participant Auth as Auth / Membership Service
  participant DB as PostgreSQL
  Staff->>UI: Submit credentials
  UI->>API: POST /api/v1/auth/token/
  API->>Auth: Authenticate credentials
  Auth->>DB: Verify user and active memberships
  DB-->>Auth: User + memberships
  Auth-->>API: JWT pair + permitted memberships
  API-->>UI: Access/refresh tokens and membership context
  Staff->>UI: Select active organization (if multiple)
  UI->>API: GET /api/v1/me/ (Bearer token + org context)
  API->>Auth: Validate membership and scope
  Auth-->>UI: Profile, active organization, role and permissions
```

## Asynchronous AI task
```mermaid
sequenceDiagram
  actor User
  participant UI as React UI
  participant Django as Django API
  participant DB as PostgreSQL
  participant Redis
  participant Worker as Celery Worker
  participant AI as FastAPI AI Service
  User->>UI: Request generation / translation / validation
  UI->>Django: POST /api/v1/ai/tasks/
  Django->>DB: Create AITask(Queued, idempotency key)
  Django->>Redis: Enqueue task ID
  Django-->>UI: 202 Accepted + task ID
  Redis-->>Worker: Task available
  Worker->>Django: Claim task / mark Processing
  Worker->>AI: POST internal processing endpoint + short-lived service token
  AI-->>Worker: Structured processing result
  Worker->>Django: Persist result through Django service layer
  Django->>DB: Update Completed / Failed and result
  loop While processing
    UI->>Django: GET /api/v1/ai/tasks/{id}/
    Django-->>UI: Processing
  end
  UI->>Django: GET /api/v1/ai/tasks/{id}/
  Django-->>UI: Completed + result summary (or Failed)
```

## Campaign distribution
```mermaid
sequenceDiagram
  actor Manager
  participant UI as React Staff UI
  participant API as Django API
  participant DB as PostgreSQL
  participant Queue as Redis/Celery
  participant Adapter as Simulated Adapter
  Manager->>UI: Schedule / launch approved campaign
  UI->>API: POST /api/v1/campaigns/{id}/distributions/
  API->>DB: Validate tenant, campaign, audience, content and channel types
  API->>DB: Create DistributionJob and recipient/channel DeliveryRecords
  API->>Queue: Enqueue distribution job
  API-->>UI: 202 Accepted + distribution ID
  Queue-->>Adapter: Execute simulated deliveries
  Adapter->>DB: Record DeliveryAttempt and DeliveryRecord outcome via Django worker logic
  Adapter-->>API: Simulated result
  Manager->>UI: View progress / analytics
  UI->>API: GET distribution and analytics endpoints
  API-->>UI: Aggregated statuses and metrics
```

## Recipient channel subscription and feedback
```mermaid
sequenceDiagram
  actor Recipient
  participant UI as Recipient Portal
  participant API as Django API
  participant DB as PostgreSQL
  Recipient->>UI: Browse channel directory
  UI->>API: GET /api/v1/recipient/channels/
  API->>DB: Return public channels and permitted private invitations
  DB-->>UI: Discoverable channels
  Recipient->>UI: Subscribe to public channel
  UI->>API: POST /api/v1/recipient/subscriptions/
  API->>DB: Validate PUBLISHING type and visibility
  API->>DB: Create/update subscription
  API-->>UI: Subscription result
  Recipient->>UI: Submit campaign feedback
  UI->>API: POST /api/v1/recipient/feedback/
  API->>DB: Store campaign-linked feedback (delivery link optional)
  API-->>UI: Confirmation
```
