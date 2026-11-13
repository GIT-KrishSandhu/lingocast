export type CampaignType = 'AWARENESS' | 'EMERGENCY' | 'EDUCATIONAL' | 'ORGANIZATIONAL';

export type CampaignStatus =
  | 'DRAFT'
  | 'IN_REVIEW'
  | 'APPROVED'
  | 'REJECTED'
  | 'SCHEDULED'
  | 'RUNNING'
  | 'COMPLETED'
  | 'CANCELLED';

export interface CampaignSegmentDetail {
  id: string;
  name: string;
  description: string;
  matching_count: number;
}

export interface CampaignAssignmentDetail {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  role: string;
}

export interface Campaign {
  id: string;
  organization: string;
  title: string;
  description: string;
  campaign_type: CampaignType;
  objectives: string;
  starts_at: string | null;
  ends_at: string | null;
  status: CampaignStatus;
  created_by_membership: string;
  created_by_name?: string;
  approved_by_membership: string | null;
  approved_by_name?: string;
  rejection_reason: string;
  reviewed_at: string | null;
  segments: CampaignSegmentDetail[];
  assignments: CampaignAssignmentDetail[];
  contents?: Array<{ id: string; language: string; subject: string; content: string; content_status: string }>;
  created_at: string;
  updated_at: string;
}

export interface CampaignCreateInput {
  title: string;
  description?: string;
  campaign_type: CampaignType;
  objectives?: string;
  starts_at?: string | null;
  ends_at?: string | null;
  segment_ids?: string[];
}

