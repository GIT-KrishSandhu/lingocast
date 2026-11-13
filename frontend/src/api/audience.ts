import { apiClient } from './client';
import { AudienceRecord, AudienceRecordInput, AudienceImportResult } from '@/types/audience';
import { PaginatedResponse } from '@/types/api';

export const audienceApi = {
  list: async (params?: Record<string, unknown>): Promise<PaginatedResponse<AudienceRecord>> => {
    const response = await apiClient.get<PaginatedResponse<AudienceRecord>>('/audience/', { params });
    return response.data;
  },

  get: async (id: string): Promise<AudienceRecord> => {
    const response = await apiClient.get<AudienceRecord>(`/audience/${id}/`);
    return response.data;
  },

  create: async (data: AudienceRecordInput): Promise<AudienceRecord> => {
    const response = await apiClient.post<AudienceRecord>('/audience/', data);
    return response.data;
  },

  update: async (id: string, data: Partial<AudienceRecordInput>): Promise<AudienceRecord> => {
    const response = await apiClient.patch<AudienceRecord>(`/audience/${id}/`, data);
    return response.data;
  },

  toggleStatus: async (id: string, is_active: boolean): Promise<AudienceRecord> => {
    const response = await apiClient.patch<AudienceRecord>(`/audience/${id}/status/`, { is_active });
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/audience/${id}/`);
  },

  importCsv: async (fileOrText: File | string): Promise<AudienceImportResult> => {
    if (typeof fileOrText === 'string') {
      const response = await apiClient.post<AudienceImportResult>('/audience/import/', {
        csv_data: fileOrText,
      });
      return response.data;
    }

    const formData = new FormData();
    formData.append('file', fileOrText);
    const response = await apiClient.post<AudienceImportResult>('/audience/import/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },
};

