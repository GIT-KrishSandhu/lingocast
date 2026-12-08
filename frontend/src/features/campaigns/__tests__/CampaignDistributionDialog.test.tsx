import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { I18nProvider } from '@/i18n';
import { CampaignDistributionDialog } from '../CampaignDistributionDialog';
import { distributionsApi } from '@/api/distributions';
import { Campaign } from '@/types/campaign';

vi.mock('@/api/distributions', () => ({
  distributionsApi: {
    listDirectoryChannels: vi.fn(),
    listCampaignJobs: vi.fn(),
    createJob: vi.fn(),
    getJob: vi.fn(),
    getJobDeliveries: vi.fn(),
    getDeliveryAttempts: vi.fn(),
    cancelJob: vi.fn(),
  },
}));

const sampleCampaign: Campaign = {
  id: 'camp-1',
  organization: 'org-1',
  title: 'Polio Immunization 2026',
  description: 'Public health campaign',
  campaign_type: 'AWARENESS',
  objectives: 'Reach households',
  starts_at: null,
  ends_at: null,
  status: 'APPROVED',
  created_by_membership: 'mem-1',
  created_by_name: 'Admin',
  approved_by_membership: 'mem-1',
  rejection_reason: '',
  reviewed_at: null,
  segments: [],
  assignments: [],
  contents: [],
  created_at: '2026-12-08T00:00:00Z',
  updated_at: '2026-12-08T00:00:00Z',
};

function makeStore(lang = 'en') {
  return configureStore({
    reducer: { auth: authReducer },
    preloadedState: {
      auth: {
        isAuthenticated: true,
        actorType: 'staff' as const,
        user: { id: 'u1', email: 'admin@example.org', full_name: 'Admin', preferred_language: lang } as any,
        activeOrganization: { id: 'org-1', name: 'Health Dept', role: 'ORG_ADMIN' as const },
        memberships: [],
        permissions: ['campaign.manage'],
        isLoading: false,
        isInitialized: true,
        error: null,
        fieldErrors: null,
      },
    },
  });
}

describe('CampaignDistributionDialog', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (distributionsApi.listDirectoryChannels as any).mockResolvedValue([
      {
        id: 'ch-web',
        organization: null,
        organization_name: null,
        channel_type: 'DELIVERY_MEDIUM',
        medium_code: 'WEB_BROADCAST',
        name: 'Web Broadcast',
        description: 'Portal broadcast',
        visibility: null,
        status: 'ACTIVE',
      },
      {
        id: 'ch-email',
        organization: null,
        organization_name: null,
        channel_type: 'DELIVERY_MEDIUM',
        medium_code: 'EMAIL',
        name: 'Email',
        description: 'Email medium',
        visibility: null,
        status: 'ACTIVE',
      },
    ]);
    (distributionsApi.listCampaignJobs as any).mockResolvedValue([]);
  });

  afterEach(() => {
    cleanup();
  });

  it('loads channels, launches immediate distribution, and inspects deliveries/attempts', async () => {
    (distributionsApi.createJob as any).mockResolvedValue({
      id: 'job-1',
      organization: 'org-1',
      campaign: 'camp-1',
      campaign_title: 'Polio Immunization 2026',
      channels: [],
      status: 'COMPLETED',
      scheduled_at: null,
      started_at: '2026-12-08T00:00:00Z',
      completed_at: '2026-12-08T00:00:01Z',
      cancelled_at: null,
      simulation_mode: 'NORMAL',
      total_targets: 1,
      queued_count: 0,
      sent_count: 0,
      delivered_count: 1,
      failed_count: 0,
      created_by_name: 'Admin',
      created_at: '2026-12-08T00:00:00Z',
    });
    (distributionsApi.getJobDeliveries as any).mockResolvedValue({
      results: [
        {
          id: 'del-1',
          distribution_job: 'job-1',
          campaign: 'camp-1',
          channel: 'ch-web',
          channel_name: 'Web Broadcast',
          medium_code: 'WEB_BROADCAST',
          recipient_name: 'Vikram Seth',
          recipient_email: 'citizen@example.org',
          delivered_language: 'ur',
          rendered_subject: 'Alert',
          rendered_body: 'Body',
          status: 'DELIVERED',
          attempt_count: 1,
          max_attempts: 3,
          provider_reference: 'sim-web_broadcast-123',
          error_code: '',
          error_message: '',
          queued_at: '2026-12-08T00:00:00Z',
          sent_at: '2026-12-08T00:00:01Z',
          delivered_at: '2026-12-08T00:00:01Z',
          read_at: null,
          failed_at: null,
        },
      ],
    });
    (distributionsApi.getDeliveryAttempts as any).mockResolvedValue([
      {
        id: 'att-1',
        delivery_record: 'del-1',
        attempt_number: 1,
        status: 'DELIVERED',
        provider_reference: 'sim-web_broadcast-123',
        error_classification: 'NONE',
        error_message: '',
        retry_eligible: false,
        next_retry_at: null,
        attempted_at: '2026-12-08T00:00:01Z',
      },
    ]);

    render(
      <Provider store={makeStore('en')}>
        <I18nProvider>
          <CampaignDistributionDialog open={true} campaign={sampleCampaign} onClose={vi.fn()} />
        </I18nProvider>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Web Broadcast')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Launch Distribution' }));

    await waitFor(() => {
      expect(distributionsApi.createJob).toHaveBeenCalledWith('camp-1', { channel_ids: ['ch-web'] });
      expect(screen.getByText('COMPLETED')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'View Deliveries' }));

    await waitFor(() => {
      expect(screen.getByText('Vikram Seth')).toBeInTheDocument();
      expect(screen.getByText('DELIVERED')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Attempt History' }));

    await waitFor(() => {
      expect(screen.getByText(/sim-web_broadcast-123/)).toBeInTheDocument();
    });
  });

  it('renders localized Urdu RTL labels when preferred_language is ur', async () => {
    render(
      <Provider store={makeStore('ur')}>
        <I18nProvider>
          <CampaignDistributionDialog open={true} campaign={sampleCampaign} onClose={vi.fn()} />
        </I18nProvider>
      </Provider>
    );

    await waitFor(() => {
      expect(document.documentElement.dir).toBe('rtl');
      expect(screen.getByText(/کثیر چینل مہم کی تقسیم/)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'تقسیم شروع کریں' })).toBeInTheDocument();
    });
  });
});
