import { apiClient } from './client';
import { AudienceSegment, SegmentCriteria, SegmentPreviewResponse } from '@/types/segment';
import { PaginatedResponse } from '@/types/api';

export const segmentsApi = {
  list: async (params?: Record<string, unknown>): Promise<PaginatedResponse<AudienceSegment>> => {
    const response = await apiClient.get<PaginatedResponse<AudienceSegment>>('/segments/', { params });
    return response.data;
  },

  get: async (id: string): Promise<AudienceSegment> => {
    const response = await apiClient.get<AudienceSegment>(`/segments/${id}/`);
    return response.data;
  },

  create: async (data: { name: string; description?: string; criteria: SegmentCriteria }): Promise<AudienceSegment> => {
    const response = await apiClient.post<AudienceSegment>('/segments/', data);
    return response.data;
  },

  update: async (
    id: string,
    data: { name?: string; description?: string; criteria?: SegmentCriteria }
  ): Promise<AudienceSegment> => {
    const response = await apiClient.patch<AudienceSegment>(`/segments/${id}/`, data);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/segments/${id}/`);
  },

  preview: async (criteria: SegmentCriteria): Promise<SegmentPreviewResponse> => {
    const response = await apiClient.post<SegmentPreviewResponse>('/segments/preview/', { criteria });
    return response.data;
  },
};

