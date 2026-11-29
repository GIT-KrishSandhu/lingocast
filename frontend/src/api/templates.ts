import { apiClient } from './client';
import {
  CommunicationTemplate,
  TemplateCreateInput,
  TemplatePreviewResponse,
  PlaceholderCatalogItem,
  CampaignContent,
} from '@/types/template';

export interface TemplateListParams {
  search?: string;
  category?: string;
  language?: string;
}

export interface TemplateListResponse {
  count: number;
  results: CommunicationTemplate[];
}

export const templatesApi = {
  list: async (params?: TemplateListParams): Promise<TemplateListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.search) searchParams.append('search', params.search);
    if (params?.category) searchParams.append('category', params.category);
    if (params?.language) searchParams.append('language', params.language);

    const query = searchParams.toString();
    const url = `/templates/${query ? `?${query}` : ''}`;
    const response = await apiClient.get<TemplateListResponse>(url);
    return response.data;
  },

  get: async (id: string): Promise<CommunicationTemplate> => {
    const response = await apiClient.get<CommunicationTemplate>(`/templates/${id}/`);
    return response.data;
  },

  create: async (data: TemplateCreateInput): Promise<CommunicationTemplate> => {
    const response = await apiClient.post<CommunicationTemplate>('/templates/', data);
    return response.data;
  },

  update: async (id: string, data: Partial<TemplateCreateInput>): Promise<CommunicationTemplate> => {
    const response = await apiClient.patch<CommunicationTemplate>(`/templates/${id}/`, data);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/templates/${id}/`);
  },

  preview: async (
    id: string,
    context?: Record<string, string>,
    translateToLanguage?: string
  ): Promise<TemplatePreviewResponse> => {
    const response = await apiClient.post<TemplatePreviewResponse>(
      `/templates/${id}/preview/`,
      {
        sample_context: context || {},
        ...(translateToLanguage ? { translate_to_language: translateToLanguage } : {}),
      },
      { timeout: 20000 }
    );
    return response.data;
  },

  renderPreviewRaw: async (data: {
    subject?: string;
    body_template: string;
    language?: string;
    translate_to_language?: string;
    sample_context?: Record<string, string>;
  }): Promise<TemplatePreviewResponse> => {
    const response = await apiClient.post<TemplatePreviewResponse>('/templates/render-preview/', data, {
      timeout: 20000,
    });
    return response.data;
  },

  getCatalog: async (): Promise<{ catalog: PlaceholderCatalogItem[] }> => {
    const response = await apiClient.get<{ catalog: PlaceholderCatalogItem[] }>('/templates/catalog/');
    return response.data;
  },

  // Campaign Content Operations
  getCampaignContents: async (campaignId: string): Promise<CampaignContent[]> => {
    const response = await apiClient.get<CampaignContent[]>(`/campaigns/${campaignId}/contents/`);
    return response.data;
  },

  createCampaignContent: async (
    campaignId: string,
    data: { language: string; subject?: string; content: string }
  ): Promise<CampaignContent> => {
    const response = await apiClient.post<CampaignContent>(`/campaigns/${campaignId}/contents/`, data);
    return response.data;
  },

  updateCampaignContent: async (
    campaignId: string,
    contentId: string,
    data: Partial<{ language: string; subject: string; content: string; content_status: string }>
  ): Promise<CampaignContent> => {
    const response = await apiClient.patch<CampaignContent>(
      `/campaigns/${campaignId}/contents/${contentId}/`,
      data
    );
    return response.data;
  },

  deleteCampaignContent: async (campaignId: string, contentId: string): Promise<void> => {
    await apiClient.delete(`/campaigns/${campaignId}/contents/${contentId}/`);
  },

  selectTemplateForCampaign: async (
    campaignId: string,
    templateId: string
  ): Promise<{ message: string; campaign_template_id: string; content: CampaignContent }> => {
    const response = await apiClient.post(`/campaigns/${campaignId}/select-template/`, {
      template_id: templateId,
    });
    return response.data;
  },
};

