import { apiClient } from './client';
import type { StaffMemberDetail, ProvisionStaffRequest, StaffRole, MembershipStatus } from '@/types/auth';

export type StaffMembership = StaffMemberDetail;

export const organizationsApi = {
  listStaff: async (orgId: string): Promise<StaffMemberDetail[]> => {
    const response = await apiClient.get<StaffMemberDetail[]>(`/organizations/${orgId}/staff/`);
    return response.data;
  },

  provisionStaff: async (orgId: string, data: ProvisionStaffRequest): Promise<StaffMemberDetail> => {
    const response = await apiClient.post<StaffMemberDetail>(`/organizations/${orgId}/staff/`, data);
    return response.data;
  },

  updateStaff: async (
    orgId: string,
    membershipId: string,
    data: { role?: StaffRole; status?: MembershipStatus }
  ): Promise<StaffMemberDetail> => {
    const response = await apiClient.patch<StaffMemberDetail>(
      `/organizations/${orgId}/staff/${membershipId}/`,
      data
    );
    return response.data;
  },
};


