import { apiClient } from './client';
import { Campaign, CampaignCreateInput } from '@/types/campaign';
import { StaffMemberDetail } from '@/types/auth';

export interface CampaignListParams {
  search?: string;
  status?: string;
  campaign_type?: string;
}

export interface CampaignListResponse {
  count: number;
  results: Campaign[];
}

export const campaignsApi = {
  list: async (params?: CampaignListParams): Promise<CampaignListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.search) searchParams.append('search', params.search);
    if (params?.status) searchParams.append('status', params.status);
    if (params?.campaign_type) searchParams.append('campaign_type', params.campaign_type);

    const query = searchParams.toString();
    const url = `/campaigns/${query ? `?${query}` : ''}`;
    const response = await apiClient.get<CampaignListResponse>(url);
    return response.data;
  },

  get: async (id: string): Promise<Campaign> => {
    const response = await apiClient.get<Campaign>(`/campaigns/${id}/`);
    return response.data;
  },

  create: async (data: CampaignCreateInput): Promise<Campaign> => {
    const response = await apiClient.post<Campaign>('/campaigns/', data);
    return response.data;
  },

  update: async (id: string, data: Partial<CampaignCreateInput>): Promise<Campaign> => {
    const response = await apiClient.patch<Campaign>(`/campaigns/${id}/`, data);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/campaigns/${id}/`);
  },

  submitForReview: async (id: string): Promise<Campaign> => {
    const response = await apiClient.post<Campaign>(`/campaigns/${id}/submit/`);
    return response.data;
  },

  approve: async (id: string): Promise<Campaign> => {
    const response = await apiClient.post<Campaign>(`/campaigns/${id}/approve/`);
    return response.data;
  },

  reject: async (id: string, reason: string): Promise<Campaign> => {
    const response = await apiClient.post<Campaign>(`/campaigns/${id}/reject/`, { reason });
    return response.data;
  },

  listAssignableStaff: async (): Promise<StaffMemberDetail[]> => {
    const response = await apiClient.get<StaffMemberDetail[]>('/campaigns/assignable-staff/');
    return response.data;
  },

  assignStaff: async (id: string, membershipId: string): Promise<void> => {
    await apiClient.post(`/campaigns/${id}/assignments/`, { membership_id: membershipId });
  },

  unassignStaff: async (id: string, membershipId: string): Promise<void> => {
    await apiClient.delete(`/campaigns/${id}/assignments/${membershipId}/`);
  },
};

