import { apiClient } from './client';
import type {
  LoginRequest,
  LoginResponse,
  RegisterRecipientRequest,
  TokenRefreshRequest,
  TokenRefreshResponse,
  MeResponse,
  OrganizationSummary,
  SelectActiveOrgRequest,
  SelectActiveOrgResponse,
  StaffUser,
  RecipientUser,
} from '@/types/auth';

export const authApi = {
  login: async (credentials: LoginRequest): Promise<LoginResponse> => {
    const response = await apiClient.post<LoginResponse>('/auth/token/', credentials);
    return response.data;
  },

  registerRecipient: async (data: RegisterRecipientRequest): Promise<LoginResponse> => {
    const response = await apiClient.post<LoginResponse>('/auth/register/', data);
    return response.data;
  },

  refreshToken: async (data: TokenRefreshRequest): Promise<TokenRefreshResponse> => {
    const response = await apiClient.post<TokenRefreshResponse>('/auth/token/refresh/', data);
    return response.data;
  },

  logout: async (): Promise<{ detail: string }> => {
    const response = await apiClient.post<{ detail: string }>('/auth/logout/');
    return response.data;
  },

  getMe: async (): Promise<MeResponse> => {
    const response = await apiClient.get<MeResponse>('/me/');
    return response.data;
  },

  updateProfile: async (data: {
    full_name?: string;
    phone?: string;
    preferred_language?: string;
  }): Promise<{ actor_type: string; user: StaffUser | RecipientUser }> => {
    const response = await apiClient.patch<{ actor_type: string; user: StaffUser | RecipientUser }>(
      '/me/',
      data
    );
    return response.data;
  },

  getMineOrganizations: async (): Promise<OrganizationSummary[]> => {
    const response = await apiClient.get<OrganizationSummary[]>('/organizations/mine/');
    return response.data;
  },

  selectActiveOrganization: async (
    data: SelectActiveOrgRequest
  ): Promise<SelectActiveOrgResponse> => {
    const response = await apiClient.post<SelectActiveOrgResponse>('/organizations/active/', data);
    return response.data;
  },
};

