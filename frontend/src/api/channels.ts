import { apiClient } from './client';

export interface RecipientChannelItem {
  id: string;
  organization: string;
  organization_name: string;
  name: string;
  description: string;
  medium_code: string | null;
  visibility: 'PUBLIC' | 'PRIVATE';
  status: string;
  is_subscribed: boolean;
  subscription_status: string | null;
  created_at: string;
}

export interface ChannelSubscriptionItem {
  id: string;
  channel: string;
  channel_name: string;
  channel_description: string;
  channel_visibility: 'PUBLIC' | 'PRIVATE';
  medium_code: string | null;
  organization_name: string;
  status: 'ACTIVE' | 'UNSUBSCRIBED' | 'PENDING';
  subscribed_at: string;
  unsubscribed_at: string | null;
}

export interface ChannelInvitationItem {
  id: string;
  channel: string;
  channel_name: string;
  organization_name: string;
  invitee_email: string;
  status: 'PENDING' | 'ACCEPTED' | 'DECLINED' | 'EXPIRED';
  expires_at: string;
  accepted_at: string | null;
  created_at: string;
}

export const channelsApi = {
  discoverPortalChannels: async (): Promise<{ count: number; results: RecipientChannelItem[] }> => {
    const res = await apiClient.get('/portal/channels/');
    return res.data;
  },

  getSubscriptions: async (): Promise<{
    count: number;
    active_count: number;
    results: ChannelSubscriptionItem[];
  }> => {
    const res = await apiClient.get('/portal/subscriptions/');
    return res.data;
  },

  subscribe: async (channelId: string): Promise<ChannelSubscriptionItem> => {
    const res = await apiClient.post('/portal/subscriptions/', { channel_id: channelId });
    return res.data;
  },

  unsubscribe: async (channelId: string): Promise<ChannelSubscriptionItem> => {
    const res = await apiClient.post(`/portal/subscriptions/${channelId}/unsubscribe/`, {});
    return res.data;
  },

  getInvitations: async (): Promise<{ count: number; results: ChannelInvitationItem[] }> => {
    const res = await apiClient.get('/portal/invitations/');
    return res.data;
  },

  acceptInvitation: async (payload: { invitation_id?: string; token?: string }) => {
    const res = await apiClient.post('/portal/invitations/accept/', payload);
    return res.data;
  },

  declineInvitation: async (invitationId: string): Promise<ChannelInvitationItem> => {
    const res = await apiClient.post(`/portal/invitations/${invitationId}/decline/`, {});
    return res.data;
  },
};
