# Use Case Diagram

```mermaid
flowchart LR
  Admin[Organization Administrator]
  Manager[Campaign Manager]
  Specialist[Communication Specialist]
  Recipient[Registered Recipient]
  StaffAuth((Authenticate))
  Users((Manage staff and memberships))
  Audience((Manage audience records))
  Segment((Create and manage segments))
  Campaign((Create and manage campaigns))
  Templates((Manage reusable templates))
  Content((Prepare campaign content))
  AI((Generate, translate and validate content))
  Distribute((Schedule and distribute campaign))
  Analytics((View campaign analytics))
  Directory((Discover publishing channels))
  Subscribe((Subscribe / unsubscribe))
  Receive((View recipient communications))
  Feedback((Submit feedback / response))
  Admin --> StaffAuth
  Manager --> StaffAuth
  Specialist --> StaffAuth
  Admin --> Users
  Admin --> Audience
  Manager --> Audience
  Manager --> Segment
  Manager --> Campaign
  Manager --> Distribute
  Manager --> Analytics
  Specialist --> Templates
  Specialist --> Content
  Manager --> Content
  Content --> AI
  Campaign --> Templates
  Campaign --> Segment
  Distribute --> AI
  Distribute --> Analytics
  Recipient --> Directory
  Recipient --> Subscribe
  Recipient --> Receive
  Recipient --> Feedback
```

Notes: recipient feedback and engagement are included because the official requirements explicitly require feedback/engagement. No forum or social-feed use case is implied. Organization administrators are scoped to their own organization.
