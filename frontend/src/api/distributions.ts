import { apiClient } from './client';

export interface DirectoryChannelItem {
  id: string;
  organization: string | null;
  organization_name: string | null;
  channel_type: 'PUBLISHING' | 'DELIVERY_MEDIUM';
  medium_code: string | null;
  name: string;
  description: string;
  visibility: 'PUBLIC' | 'PRIVATE' | null;
  status: string;
}

export interface DistributionJobItem {
  id: string;
  organization: string;
  campaign: string;
  campaign_title: string;
  channels: Array<{
    id: string;
    name: string;
    channel_type: string;
    medium_code: string | null;
    visibility: string | null;
  }>;
  status: 'QUEUED' | 'SCHEDULED' | 'PROCESSING' | 'COMPLETED' | 'PARTIALLY_FAILED' | 'FAILED' | 'CANCELLED';
  scheduled_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  cancelled_at: string | null;
  simulation_mode: string;
  total_targets: number;
  queued_count: number;
  sent_count: number;
  delivered_count: number;
  failed_count: number;
  created_by_name: string;
  created_at: string;
}

export interface DeliveryRecordItem {
  id: string;
  distribution_job: string;
  campaign: string;
  channel: string;
  channel_name: string;
  medium_code: string | null;
  recipient_name: string | null;
  recipient_email: string | null;
  delivered_language: string;
  rendered_subject: string;
  rendered_body: string;
  status: 'QUEUED' | 'SENT' | 'DELIVERED' | 'READ' | 'FAILED' | 'BOUNCED';
  attempt_count: number;
  max_attempts: number;
  provider_reference: string;
  error_code: string;
  error_message: string;
  queued_at: string;
  sent_at: string | null;
  delivered_at: string | null;
  read_at: string | null;
  failed_at: string | null;
}

export interface DeliveryAttemptItem {
  id: string;
  delivery_record: string;
  attempt_number: number;
  status: string;
  provider_reference: string;
  error_classification: 'NONE' | 'TRANSIENT' | 'PERMANENT';
  error_message: string;
  retry_eligible: boolean;
  next_retry_at: string | null;
  attempted_at: string;
}

export const distributionsApi = {
  listDirectoryChannels: async (): Promise<DirectoryChannelItem[]> => {
    const res = await apiClient.get('/channels/');
    return res.data;
  },

  listCampaignJobs: async (campaignId: string): Promise<DistributionJobItem[]> => {
    const res = await apiClient.get(`/campaigns/${campaignId}/distributions/`);
    return res.data;
  },

  createJob: async (
    campaignId: string,
    payload: {
      channel_ids: string[];
      scheduled_at?: string | null;
      simulation_mode?: 'NORMAL' | 'SIMULATE_TRANSIENT' | 'SIMULATE_PERMANENT';
    }
  ): Promise<DistributionJobItem> => {
    const res = await apiClient.post(`/campaigns/${campaignId}/distributions/`, payload);
    return res.data;
  },

  getJob: async (jobId: string): Promise<DistributionJobItem> => {
    const res = await apiClient.get(`/distributions/${jobId}/`);
    return res.data;
  },

  getJobDeliveries: async (
    jobId: string
  ): Promise<{ results?: DeliveryRecordItem[] } | DeliveryRecordItem[]> => {
    const res = await apiClient.get(`/distributions/${jobId}/deliveries/`);
    return res.data;
  },

  getDeliveryAttempts: async (jobId: string, deliveryId: string): Promise<DeliveryAttemptItem[]> => {
    const res = await apiClient.get(`/distributions/${jobId}/deliveries/${deliveryId}/attempts/`);
    return res.data;
  },

  cancelJob: async (jobId: string): Promise<DistributionJobItem> => {
    const res = await apiClient.post(`/distributions/${jobId}/cancel/`, {});
    return res.data;
  },
};
