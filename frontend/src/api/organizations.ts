import { apiClient } from './client';

export interface StaffMembership {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  role: 'ORG_ADMIN' | 'CAMPAIGN_MANAGER' | 'COMMUNICATION_SPECIALIST';
  status: 'ACTIVE' | 'INACTIVE' | 'SUSPENDED';
}

export const organizationsApi = {
  listStaff: async (orgId: string): Promise<StaffMembership[]> => {
    const response = await apiClient.get<StaffMembership[]>(`/organizations/${orgId}/staff/`);
    return response.data;
  },
};

