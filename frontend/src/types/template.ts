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
}

export interface PlaceholderCatalogItem {
  placeholder: string;
  token: string;
  description: string;
}

export interface CampaignContent {
  id: string;
  campaign: string;
  language: string;
  subject: string;
  content: string;
  content_status: string;
  created_at: string;
  updated_at: string;
}

