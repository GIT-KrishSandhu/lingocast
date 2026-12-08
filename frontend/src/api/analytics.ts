import { apiClient } from './client';

export interface AnalyticsScope {
  organization_id: string;
  organization_name: string;
  campaign_id: string | null;
  campaign_title: string | null;
  start_date: string | null;
  end_date: string | null;
}

export interface DeliveryMetrics {
  total_intended: number;
  delivered_count: number;
  failed_count: number;
  pending_count: number;
  delivery_success_rate: number;
  denominator: number;
  simulated_only: boolean;
}

export interface EngagementMetrics {
  total_events: number;
  unique_engaged_recipients: number;
  views: number;
  opens: number;
  clicks: number;
  responses: number;
  participations: number;
  unique_opens: number;
  unique_clicks: number;
  open_rate: number;
  open_rate_denominator: number;
  click_through_rate: number;
  ctr_denominator: number;
}

export interface EngagementTrendPoint {
  date: string;
  total: number;
  OPEN: number;
  CLICK: number;
  RESPONSE: number;
  PARTICIPATION: number;
  VIEW: number;
}

export interface ChannelReachItem {
  channel_id: string;
  channel_name: string;
  medium_code: string;
  intended_count: number;
  delivered_count: number;
  failed_count: number;
  pending_count: number;
  delivery_success_rate: number;
  open_count: number;
  click_count: number;
  participation_count: number;
  response_count: number;
  simulated: boolean;
}

export interface LanguageAnalyticsItem {
  language: string;
  language_name: string;
  intended_deliveries: number;
  delivered_count: number;
  failed_count: number;
  feedback_count: number;
  positive_feedback: number;
  neutral_feedback: number;
  negative_feedback: number;
  content_variants_count: number;
}

export interface FeedbackSentimentSummary {
  total_feedback: number;
  by_category: {
    GENERAL: number;
    QUESTION: number;
    COMPLAINT: number;
    SUGGESTION: number;
  };
  sentiment: {
    completed_count: number;
    positive: number;
    neutral: number;
    negative: number;
    pending: number;
    skipped: number;
    failed: number;
    coverage_pct: number;
  };
}

export interface CampaignAnalyticsResponse {
  scope: AnalyticsScope;
  delivery_metrics: DeliveryMetrics;
  engagement_metrics: EngagementMetrics;
  engagement_trends: EngagementTrendPoint[];
  channel_reach: ChannelReachItem[];
  language_analytics: {
    delivery_language_field: string;
    feedback_language_field: string;
    items: LanguageAnalyticsItem[];
  };
  feedback_sentiment: FeedbackSentimentSummary;
}

export interface AnalyticsQueryParams {
  campaignId?: string;
  startDate?: string;
  endDate?: string;
}

export const analyticsApi = {
  getAnalytics: async (params: AnalyticsQueryParams = {}): Promise<CampaignAnalyticsResponse> => {
    const query: Record<string, string> = {};
    if (params.startDate) query.start_date = params.startDate;
    if (params.endDate) query.end_date = params.endDate;

    const url = params.campaignId
      ? `/campaigns/${params.campaignId}/analytics/`
      : '/engagement/analytics/';

    const response = await apiClient.get<CampaignAnalyticsResponse>(url, { params: query });
    return response.data;
  },
};
