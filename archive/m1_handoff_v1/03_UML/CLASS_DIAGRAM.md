# Conceptual Class Diagram — Implementation Baseline

This diagram captures the agreed domain model and the conservative defaults documented in the decision register. Exact field types and indexes are finalized in the ERD. Keep tenant ownership explicit.

```mermaid
classDiagram
  class Organization {
    +UUID id
    +string name
    +string slug
    +string status
    +datetime created_at
  }
  class StaffUser {
    +UUID id
    +string email
    +string password_hash
    +string full_name
    +boolean is_active
  }
  class OrganizationMembership {
    +UUID id
    +UUID organization_id
    +UUID staff_user_id
    +enum role
    +string status
  }
  class Recipient {
    +UUID id
    +string email
    +string phone
    +string full_name
    +string preferred_language
    +boolean is_active
  }
  class AudienceRecord {
    +UUID id
    +UUID organization_id
    +UUID recipient_id nullable
    +string full_name
    +string email
    +string phone
    +int age
    +string gender
    +string occupation
    +string preferred_language
    +string state
    +string district
    +string city
    +boolean is_active
  }
  class AudienceSegment {
    +UUID id
    +UUID organization_id
    +string name
    +json criteria
    +datetime created_at
  }
  class Campaign {
    +UUID id
    +UUID organization_id
    +UUID created_by_membership_id
    +string title
    +text description
    +string campaign_type
    +text objectives
    +string status
    +datetime starts_at
    +datetime ends_at
    +datetime submitted_at nullable
    +UUID approved_by_membership_id nullable
  }
  class CampaignAssignment {
    +UUID campaign_id
    +UUID membership_id
    +datetime assigned_at
  }
  class CampaignSegment {
    +UUID campaign_id
    +UUID segment_id
  }
  class CommunicationTemplate {
    +UUID id
    +UUID organization_id
    +string name
    +string category
    +string language
    +string subject
    +text content
    +json placeholders
    +boolean is_active
  }
  class CampaignTemplate {
    +UUID campaign_id
    +UUID template_id
    +datetime selected_at
  }
  class CampaignContent {
    +UUID id
    +UUID campaign_id
    +string language
    +string subject
    +text content
    +string content_status
    +datetime created_at
  }
  class Channel {
    +UUID id
    +UUID organization_id nullable
    +enum channel_type
    +string name
    +string medium_code nullable
    +string visibility nullable
    +string status
    +json configuration
  }
  class ChannelSubscription {
    +UUID id
    +UUID channel_id
    +UUID recipient_id
    +string status
    +datetime subscribed_at
  }
  class ChannelInvitation {
    +UUID id
    +UUID channel_id
    +string invitee_email
    +UUID recipient_id nullable
    +string token_hash
    +datetime expires_at
    +datetime accepted_at nullable
  }
  class CampaignChannel {
    +UUID campaign_id
    +UUID channel_id
  }
  class CampaignDeliveryMedium {
    +UUID campaign_id
    +UUID channel_id
  }
  class AITask {
    +UUID id
    +UUID organization_id nullable
    +UUID campaign_id nullable
    +UUID requested_by_membership_id nullable
    +string task_type
    +string status
    +string idempotency_key
    +int retry_count
    +json input_payload
    +json result_payload
    +text error_summary
  }
  class DistributionJob {
    +UUID id
    +UUID campaign_id
    +string status
    +datetime scheduled_at
    +datetime started_at nullable
    +datetime completed_at nullable
  }
  class DeliveryRecord {
    +UUID id
    +UUID distribution_job_id
    +UUID channel_id
    +UUID audience_record_id nullable
    +UUID recipient_id nullable
    +string status
    +datetime queued_at
    +datetime delivered_at nullable
  }
  class DeliveryAttempt {
    +UUID id
    +UUID delivery_record_id
    +int attempt_number
    +string status
    +string provider_reference nullable
    +text error_message
    +datetime attempted_at
  }
  class EngagementEvent {
    +UUID id
    +UUID delivery_record_id nullable
    +UUID campaign_id
    +UUID recipient_id nullable
    +string event_type
    +datetime occurred_at
    +json metadata
  }
  class RecipientFeedback {
    +UUID id
    +UUID campaign_id
    +UUID recipient_id nullable
    +UUID delivery_record_id nullable
    +string feedback_type
    +text message
    +datetime submitted_at
  }
  class FeedbackAnalysis {
    +UUID id
    +UUID feedback_id
    +string sentiment
    +json analysis_result
    +datetime analyzed_at
  }

  Organization "1" --> "0..*" OrganizationMembership
  StaffUser "1" --> "0..*" OrganizationMembership
  Organization "1" --> "0..*" AudienceRecord
  Recipient "0..1" <-- "0..*" AudienceRecord : linked recipient
  Organization "1" --> "0..*" AudienceSegment
  Organization "1" --> "0..*" Campaign
  Campaign "1" --> "0..*" CampaignAssignment
  OrganizationMembership "1" --> "0..*" CampaignAssignment
  Campaign "1" --> "0..*" CampaignSegment
  AudienceSegment "1" --> "0..*" CampaignSegment
  Organization "1" --> "0..*" CommunicationTemplate
  Campaign "1" --> "0..*" CampaignTemplate
  CommunicationTemplate "1" --> "0..*" CampaignTemplate
  Campaign "1" --> "0..*" CampaignContent
  Organization "0..1" --> "0..*" Channel
  Channel "1" --> "0..*" ChannelSubscription
  Recipient "1" --> "0..*" ChannelSubscription
  Channel "1" --> "0..*" ChannelInvitation
  Campaign "1" --> "0..*" CampaignChannel
  Channel "1" --> "0..*" CampaignChannel
  Campaign "1" --> "0..*" CampaignDeliveryMedium
  Channel "1" --> "0..*" CampaignDeliveryMedium
  Campaign "0..1" --> "0..*" AITask
  Organization "0..1" --> "0..*" AITask
  Campaign "1" --> "0..*" DistributionJob
  DistributionJob "1" --> "0..*" DeliveryRecord
  Channel "1" --> "0..*" DeliveryRecord
  AudienceRecord "0..1" --> "0..*" DeliveryRecord
  Recipient "0..1" --> "0..*" DeliveryRecord
  DeliveryRecord "1" --> "0..*" DeliveryAttempt
  DeliveryRecord "0..1" --> "0..*" EngagementEvent
  Campaign "1" --> "0..*" EngagementEvent
  Campaign "1" --> "0..*" RecipientFeedback
  RecipientFeedback "0..1" --> "0..1" FeedbackAnalysis
```

## Important cardinality/constraint notes
- `AudienceRecord.recipient_id` is nullable; enforce unique `(organization_id, recipient_id)` when recipient_id is not null.
- `DeliveryRecord` must reference at least one of `audience_record_id` or `recipient_id`; both may be populated. The referenced audience record and channel must belong to the distribution campaign's organization, except platform-defined delivery media.
- `Channel.channel_type=PUBLISHING` requires organization ownership. `DELIVERY_MEDIUM` is platform-owned (`organization_id IS NULL`).
- Subscriptions and invitations may reference only `PUBLISHING` channels.
- `CampaignChannel` may reference only organization-owned `PUBLISHING` channels from the same organization as the campaign.
- `CampaignDeliveryMedium` may reference only platform-owned `DELIVERY_MEDIUM` channels.
- `CampaignContent` deliberately has no template foreign key. `CampaignTemplate` records template selection, not live content inheritance.
- One delivery record per recipient-target and channel/medium per distribution job; retries are child `DeliveryAttempt` records.
- `RecipientFeedback` always references a campaign; delivery association is optional.
- `FeedbackAnalysis` is optional, at most one current analysis per feedback in the initial model.
