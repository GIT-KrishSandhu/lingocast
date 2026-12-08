# Entity Relationship Diagram (ERD)

```mermaid
erDiagram
  ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : has
  STAFF_USER ||--o{ ORGANIZATION_MEMBERSHIP : joins
  ORGANIZATION ||--o{ AUDIENCE_RECORD : owns
  RECIPIENT o|--o{ AUDIENCE_RECORD : links
  ORGANIZATION ||--o{ AUDIENCE_SEGMENT : defines
  ORGANIZATION ||--o{ CAMPAIGN : owns
  CAMPAIGN ||--o{ CAMPAIGN_ASSIGNMENT : assigns
  ORGANIZATION_MEMBERSHIP ||--o{ CAMPAIGN_ASSIGNMENT : assigned_to
  CAMPAIGN ||--o{ CAMPAIGN_SEGMENT : targets
  AUDIENCE_SEGMENT ||--o{ CAMPAIGN_SEGMENT : selected
  ORGANIZATION ||--o{ COMMUNICATION_TEMPLATE : owns
  CAMPAIGN ||--o{ CAMPAIGN_TEMPLATE : selects
  COMMUNICATION_TEMPLATE ||--o{ CAMPAIGN_TEMPLATE : selected_as
  CAMPAIGN ||--|{ CAMPAIGN_CONTENT : contains
  ORGANIZATION o|--o{ CHANNEL : owns_publishing
  CHANNEL ||--o{ CHANNEL_SUBSCRIPTION : has
  RECIPIENT ||--o{ CHANNEL_SUBSCRIPTION : subscribes
  CHANNEL ||--o{ CHANNEL_INVITATION : invites
  CAMPAIGN ||--o{ CAMPAIGN_CHANNEL : publishes_to
  CHANNEL ||--o{ CAMPAIGN_CHANNEL : publishing_channel
  CAMPAIGN ||--o{ CAMPAIGN_DELIVERY_MEDIUM : sends_via
  CHANNEL ||--o{ CAMPAIGN_DELIVERY_MEDIUM : delivery_medium
  ORGANIZATION o|--o{ AI_TASK : scopes
  CAMPAIGN o|--o{ AI_TASK : context
  CAMPAIGN ||--o{ DISTRIBUTION_JOB : distributes
  DISTRIBUTION_JOB ||--o{ DELIVERY_RECORD : creates
  CHANNEL ||--o{ DELIVERY_RECORD : uses
  AUDIENCE_RECORD o|--o{ DELIVERY_RECORD : target
  RECIPIENT o|--o{ DELIVERY_RECORD : target
  DELIVERY_RECORD ||--o{ DELIVERY_ATTEMPT : retries
  DELIVERY_RECORD o|--o{ ENGAGEMENT_EVENT : generates
  CAMPAIGN ||--o{ ENGAGEMENT_EVENT : measures
  CAMPAIGN ||--o{ RECIPIENT_FEEDBACK : receives
  RECIPIENT_FEEDBACK o|--o{ FEEDBACK_ANALYSIS : analyzed_by

  ORGANIZATION {
    uuid id PK
    string name
    string slug UK
    string status
  }
  STAFF_USER {
    uuid id PK
    string email UK
    string password_hash
    string full_name
    boolean is_active
  }
  ORGANIZATION_MEMBERSHIP {
    uuid id PK
    uuid organization_id FK
    uuid staff_user_id FK
    string role
    string status
  }
  RECIPIENT {
    uuid id PK
    string email UK
    string phone
    string full_name
    string preferred_language
    boolean is_active
  }
  AUDIENCE_RECORD {
    uuid id PK
    uuid organization_id FK
    uuid recipient_id FK nullable
    string full_name
    string email
    string phone
    int age
    string gender
    string occupation
    string preferred_language
    string state
    string district
    string city
    boolean is_active
  }
  AUDIENCE_SEGMENT {
    uuid id PK
    uuid organization_id FK
    string name
    json criteria
  }
  CAMPAIGN {
    uuid id PK
    uuid organization_id FK
    uuid created_by_membership_id FK
    string title
    string campaign_type
    string status
    datetime starts_at
    datetime ends_at
    uuid approved_by_membership_id FK nullable
  }
  CAMPAIGN_ASSIGNMENT {
    uuid campaign_id PK,FK
    uuid membership_id PK,FK
    datetime assigned_at
  }
  CAMPAIGN_SEGMENT {
    uuid campaign_id PK,FK
    uuid segment_id PK,FK
  }
  COMMUNICATION_TEMPLATE {
    uuid id PK
    uuid organization_id FK
    string name
    string category
    string language
    string subject
    text content
    json placeholders
  }
  CAMPAIGN_TEMPLATE {
    uuid campaign_id PK,FK
    uuid template_id PK,FK
    datetime selected_at
  }
  CAMPAIGN_CONTENT {
    uuid id PK
    uuid campaign_id FK
    string language
    string subject
    text content
    string content_status
  }
  CHANNEL {
    uuid id PK
    uuid organization_id FK nullable
    string channel_type
    string name
    string medium_code nullable
    string visibility nullable
    string status
    json configuration
  }
  CHANNEL_SUBSCRIPTION {
    uuid id PK
    uuid channel_id FK
    uuid recipient_id FK
    string status
    datetime subscribed_at
  }
  CHANNEL_INVITATION {
    uuid id PK
    uuid channel_id FK
    uuid recipient_id FK nullable
    string invitee_email
    string token_hash
    datetime expires_at
    datetime accepted_at nullable
  }
  CAMPAIGN_CHANNEL {
    uuid campaign_id PK,FK
    uuid channel_id PK,FK
  }
  CAMPAIGN_DELIVERY_MEDIUM {
    uuid campaign_id PK,FK
    uuid channel_id PK,FK
  }
  AI_TASK {
    uuid id PK
    uuid organization_id FK nullable
    uuid campaign_id FK nullable
    string task_type
    string status
    string idempotency_key UK
    int retry_count
    json input_payload
    json result_payload
    text error_summary
  }
  DISTRIBUTION_JOB {
    uuid id PK
    uuid campaign_id FK
    string status
    datetime scheduled_at
    datetime started_at nullable
    datetime completed_at nullable
  }
  DELIVERY_RECORD {
    uuid id PK
    uuid distribution_job_id FK
    uuid channel_id FK
    uuid audience_record_id FK nullable
    uuid recipient_id FK nullable
    string status
    datetime queued_at
    datetime delivered_at nullable
  }
  DELIVERY_ATTEMPT {
    uuid id PK
    uuid delivery_record_id FK
    int attempt_number
    string status
    string provider_reference nullable
    text error_message
    datetime attempted_at
  }
  ENGAGEMENT_EVENT {
    uuid id PK
    uuid campaign_id FK
    uuid delivery_record_id FK nullable
    uuid recipient_id FK nullable
    string event_type
    datetime occurred_at
    json metadata
  }
  RECIPIENT_FEEDBACK {
    uuid id PK
    uuid campaign_id FK
    uuid recipient_id FK nullable
    uuid delivery_record_id FK nullable
    string feedback_type
    text message
    datetime submitted_at
  }
  FEEDBACK_ANALYSIS {
    uuid id PK
    uuid feedback_id FK UK
    string sentiment
    json analysis_result
    datetime analyzed_at
  }
```

## Data integrity rules
1. Tenant-scoped entities carry `organization_id` directly or derive it through a parent relation. All access is tenant-scoped in Django.
2. `OrganizationMembership`: unique `(organization_id, staff_user_id)`. `CampaignAssignment`: unique `(campaign_id, membership_id)` and assigned membership must belong to the campaign organization.
3. `AudienceRecord`: partial unique `(organization_id, recipient_id)` where recipient_id is not null. Email duplicate detection is organization-scoped and normalization-aware; import reports conflicts rather than silently overwriting records.
4. `CampaignSegment`: unique `(campaign_id, segment_id)`; segment and campaign must belong to same organization.
5. `CampaignTemplate`: unique `(campaign_id, template_id)`; template and campaign must belong to same organization.
6. `CampaignContent`: independent snapshot; no `template_id` FK.
7. `Channel`: `PUBLISHING` requires organization_id; `DELIVERY_MEDIUM` requires organization_id null and a unique platform medium code.
8. Subscriptions/invitations reference only publishing channels. A recipient can have at most one current subscription per channel; unsubscribe changes status instead of deleting history.
9. `CampaignChannel` requires a publishing channel owned by the campaign organization. `CampaignDeliveryMedium` requires a platform-owned delivery medium.
10. `DeliveryRecord`: at least one of audience_record_id or recipient_id is non-null. Both are allowed. Unique `(distribution_job_id, channel_id, target identity)` prevents duplicate target/channel rows within one run.
11. Each retry is a new `DeliveryAttempt`; do not create a new `DeliveryRecord` for a retry.
12. `RecipientFeedback.campaign_id` required; `delivery_record_id` optional and must belong to same campaign.
13. `FeedbackAnalysis.feedback_id` unique; analysis is optional and can be recomputed by updating the row or using a later versioning extension.
14. Use soft deactivation for organizations, memberships, audience records, templates and channels where history/audit matters. Avoid cascading deletion of delivery and analytics history.
