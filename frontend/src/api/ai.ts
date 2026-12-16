import { apiClient } from './client';
import { CampaignContent } from '@/types/template';

export interface CreateAITaskPayload {
  campaign_id: string;
  task_type?: 'CONTENT_GENERATION' | 'TRANSLATION' | 'PERSONALIZATION' | 'COMPLIANCE_VALIDATION';
  campaign_content_id?: string | null;
  idempotency_key?: string;
  input_parameters?: {
    channel_type?: string;
    tone?: string;
    length_format?: string;
    target_languages?: string[];
    source_language?: string;
    target_language?: string;
    prompt_override?: string;
    is_regeneration?: boolean;
    regeneration_instruction?: string;
    target_demographics?: Record<string, any>;
    demographic_name?: string;
    [key: string]: any;
  };
}

export interface AITaskStatusResponse {
  id: string;
  task_type: string;
  status: 'QUEUED' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
  campaign_id: string;
  campaign_content_id: string | null;
  result_metadata: Record<string, any>;
  error_detail: string;
  retry_count: number;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface SentimentAnalysisResponse {
  sentiment: string;
  sentiment_score: number;
  detected_tone: string;
  tone_alignment_score: number;
  reading_ease_score: number;
  reading_level: string;
  urgency_level: string;
  tone_improvement_suggestions: string[];
  optimized_text_preview?: string | null;
  metadata?: {
    word_count?: number;
    analyzed_language?: string;
    reading_ease_method?: string;
    reading_ease_limitation?: string;
  };
}

export interface EligibleDemoRecipient {
  audience_record_id: string;
  recipient_id: string;
  full_name: string;
  email: string;
  preferred_language: string;
  preferred_language_name: string;
  city: string;
  state: string;
}

export interface DemoDeliveryRecord {
  id: string;
  campaign: string;
  campaign_title: string;
  campaign_content: string;
  recipient: string | null;
  recipient_email: string | null;
  recipient_name: string | null;
  delivered_language: string;
  delivered_subject: string;
  delivered_body: string;
  channel_medium: string;
  status: string;
  sent_by_name: string;
  sent_at: string;
  read_at: string | null;
}

export const aiApi = {
  createTask: async (payload: CreateAITaskPayload): Promise<{ id: string; status: string; task_type: string }> => {
    const response = await apiClient.post('/ai-tasks/', payload);
    return response.data;
  },

  getTaskStatus: async (taskId: string): Promise<AITaskStatusResponse> => {
    const response = await apiClient.get(`/ai-tasks/${taskId}/status/`);
    return response.data;
  },

  reviewContent: async (
    campaignId: string,
    contentId: string,
    action: 'submit' | 'approve' | 'reject',
    feedback?: string
  ): Promise<CampaignContent> => {
    const response = await apiClient.post(
      `/campaigns/${campaignId}/contents/${contentId}/review/`,
      { action, feedback }
    );
    return response.data;
  },

  updateContent: async (
    campaignId: string,
    contentId: string,
    payload: { subject?: string | null; content: string }
  ): Promise<CampaignContent> => {
    const response = await apiClient.patch(
      `/campaigns/${campaignId}/contents/${contentId}/`,
      payload
    );
    return response.data;
  },

  evaluateContent: async (
    campaignId: string,
    contentId: string,
    channelType: string = 'EMAIL'
  ): Promise<CampaignContent> => {
    const response = await apiClient.post(
      `/campaigns/${campaignId}/contents/${contentId}/evaluate/`,
      { channel_type: channelType },
      { timeout: 20000 }
    );
    return response.data;
  },

  analyzeSentiment: async (
    campaignId: string,
    contentId: string,
    targetTone: string = 'informative'
  ): Promise<SentimentAnalysisResponse> => {
    const response = await apiClient.post(
      `/campaigns/${campaignId}/contents/${contentId}/sentiment/`,
      { target_tone: targetTone },
      { timeout: 20000 }
    );
    return response.data;
  },

  getEligibleDemoRecipients: async (
    campaignId: string
  ): Promise<{ count: number; results: EligibleDemoRecipient[] }> => {
    const response = await apiClient.get(`/campaigns/${campaignId}/eligible-demo-recipients/`);
    return response.data;
  },

  getDemoDeliveries: async (campaignId: string): Promise<DemoDeliveryRecord[]> => {
    const response = await apiClient.get(`/campaigns/${campaignId}/demo-deliveries/`);
    return response.data;
  },

  sendDemoAlert: async (
    campaignId: string,
    contentId: string,
    payload: { recipient_ids?: string[]; audience_record_ids?: string[] }
  ): Promise<{ message: string; delivered_count: number; deliveries: DemoDeliveryRecord[] }> => {
    const response = await apiClient.post(
      `/campaigns/${campaignId}/contents/${contentId}/send-demo/`,
      payload
    );
    return response.data;
  },
};
