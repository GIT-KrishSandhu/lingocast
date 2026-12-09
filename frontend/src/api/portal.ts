import { apiClient } from './client';

export interface RecipientCommunicationItem {
  id: string;
  campaign_id: string;
  campaign_title: string;
  campaign_type: string;
  organization_name: string;
  channel_medium: string;
  subject: string;
  body: string;
  language: string;
  language_name: string;
  recipient_preferred_language: string;
  recipient_preferred_language_name: string;
  is_preferred_language_match: boolean;
  available_approved_languages: string[];
  status: string;
  sent_at: string;
  read_at: string | null;
  is_acknowledged?: boolean;
}

export interface RecipientCommunicationsResponse {
  count: number;
  unread_count: number;
  results: RecipientCommunicationItem[];
}

export type EngagementEventType = 'OPEN' | 'CLICK' | 'RESPONSE' | 'PARTICIPATION' | 'VIEW';
export type FeedbackCategory = 'GENERAL' | 'QUESTION' | 'COMPLAINT' | 'SUGGESTION';
export type FeedbackAnalysisStatus = 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED' | 'SKIPPED';
export type FeedbackSentimentLabel = 'POSITIVE' | 'NEUTRAL' | 'NEGATIVE';

export interface FeedbackAnalysisSummary {
  id: string;
  status: FeedbackAnalysisStatus;
  sentiment_label: FeedbackSentimentLabel | null;
  sentiment_score: number | null;
  detected_tone: string;
  urgency_level: string;
  error_message: string;
  attempt_count: number;
  analyzed_at: string | null;
  updated_at: string;
}

export interface RecipientFeedbackItem {
  id: string;
  organization: string;
  organization_name: string;
  campaign: string;
  campaign_title: string;
  delivery_record: string | null;
  legacy_delivery_record: string | null;
  category: FeedbackCategory;
  comment: string;
  language: string;
  analysis?: FeedbackAnalysisSummary;
  created_at: string;
  updated_at: string;
}

export interface RecipientFeedbackListResponse {
  count: number;
  results: RecipientFeedbackItem[];
}

export interface SubmitFeedbackPayload {
  category: FeedbackCategory;
  comment?: string;
  delivery_id?: string;
  campaign_id?: string;
  language?: string;
  client_submission_id?: string;
}

export interface RecordEngagementPayload {
  event_type: EngagementEventType;
  delivery_id?: string;
  campaign_id?: string;
  dedup_key?: string;
  metadata?: Record<string, string>;
}

export interface PushSubscriptionItem {
  id: string;
  endpoint: string;
  user_agent: string;
  is_active: boolean;
  last_used_at: string | null;
  deactivated_at: string | null;
  deactivation_reason: string;
  created_at: string;
  updated_at: string;
}

export interface PushSubscriptionListResponse {
  vapid_public_key: string;
  push_configured: boolean;
  push_mode: string;
  active_count: number;
  results: PushSubscriptionItem[];
}

export interface RegisterPushSubscriptionPayload {
  endpoint: string;
  keys: {
    p256dh: string;
    auth: string;
  };
  user_agent?: string;
}

export const portalApi = {
  getCommunications: async (): Promise<RecipientCommunicationsResponse> => {
    const response = await apiClient.get<RecipientCommunicationsResponse>('/portal/communications/');
    return response.data;
  },

  markCommunicationRead: async (deliveryId: string): Promise<{ id: string; read_at: string }> => {
    const response = await apiClient.post<{ id: string; read_at: string }>(
      `/portal/communications/${deliveryId}/read/`
    );
    return response.data;
  },

  recordEngagement: async (payload: RecordEngagementPayload): Promise<{ id: string; event_type: EngagementEventType }> => {
    const response = await apiClient.post<{ id: string; event_type: EngagementEventType }>(
      '/portal/engagement/',
      payload
    );
    return response.data;
  },

  getFeedback: async (campaignId?: string): Promise<RecipientFeedbackListResponse> => {
    const params = campaignId ? { campaign_id: campaignId } : undefined;
    const response = await apiClient.get<RecipientFeedbackListResponse>('/portal/feedback/', { params });
    return response.data;
  },

  submitFeedback: async (payload: SubmitFeedbackPayload): Promise<RecipientFeedbackItem> => {
    const response = await apiClient.post<RecipientFeedbackItem>('/portal/feedback/', payload);
    return response.data;
  },

  getPushSubscriptions: async (): Promise<PushSubscriptionListResponse> => {
    const response = await apiClient.get<PushSubscriptionListResponse>('/portal/push-subscriptions/');
    return response.data;
  },

  registerPushSubscription: async (payload: RegisterPushSubscriptionPayload): Promise<PushSubscriptionItem> => {
    const response = await apiClient.post<PushSubscriptionItem>('/portal/push-subscriptions/', payload);
    return response.data;
  },

  deactivatePushSubscription: async (subscriptionId: string): Promise<PushSubscriptionItem> => {
    const response = await apiClient.delete<PushSubscriptionItem>(`/portal/push-subscriptions/${subscriptionId}/`);
    return response.data;
  },

  deactivatePushSubscriptionByEndpoint: async (endpoint: string): Promise<{ deactivated_count: number }> => {
    const response = await apiClient.post<{ deactivated_count: number }>('/portal/push-subscriptions/deactivate/', {
      endpoint,
    });
    return response.data;
  },
};
