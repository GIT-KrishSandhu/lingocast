import { CampaignType } from './campaign';

export interface CommunicationTemplate {
  id: string;
  organization: string;
  name: string;
  description: string;
  category: CampaignType;
  channel_types: string[];
  language: string;
  subject: string;
  body_template: string;
  placeholders: string[];
  is_active: boolean;
  created_by?: string;
  created_by_name?: string;
  created_at: string;
  updated_at: string;
}

export interface TemplateCreateInput {
  name: string;
  description?: string;
  category: CampaignType;
  channel_types?: string[];
  language: string;
  subject?: string;
  body_template: string;
}

export interface TemplatePreviewResponse {
  rendered_subject: string;
  rendered_body: string;
  placeholders_used: string[];
  context: Record<string, string>;
  template_language?: string;
  template_language_name?: string;
  preview_language?: string;
  preview_language_name?: string;
  is_translated_preview?: boolean;
}

export interface PlaceholderCatalogItem {
  placeholder: string;
  token: string;
  description: string;
}

export interface CampaignContent {
  id: string;
  campaign: string;
  parent_content?: string | null;
  language: string;
  subject: string;
  content: string;
  content_status: string;
  approval_status?: 'DRAFT' | 'PENDING_REVIEW' | 'APPROVED' | 'REVISION_REQUIRED';
  compliance_status?: 'NOT_EVALUATED' | 'PASSED' | 'FLAGGED' | 'FAILED';
  quality_score?: number | null;
  quality_metadata?: any;
  approved_by_membership?: string | null;
  approved_by_name?: string;
  reviewed_at?: string | null;
  review_feedback?: string;
  demographic_target?: string;
  created_at: string;
  updated_at: string;
}

