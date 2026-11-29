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
}

export interface RecipientCommunicationsResponse {
  count: number;
  unread_count: number;
  results: RecipientCommunicationItem[];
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
};

