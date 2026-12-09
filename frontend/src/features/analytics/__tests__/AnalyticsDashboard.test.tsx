import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { I18nProvider } from '@/i18n';
import { AnalyticsDashboard } from '../AnalyticsDashboard';
import { analyticsApi } from '@/api/analytics';
import { campaignsApi } from '@/api/campaigns';

vi.mock('@/api/analytics', () => ({
  analyticsApi: {
    getAnalytics: vi.fn(),
  },
}));

vi.mock('@/api/campaigns', () => ({
  campaignsApi: {
    list: vi.fn(),
  },
}));

// Recharts ResponsiveContainer needs non-zero dimensions in jsdom
vi.mock('recharts', async () => {
  const actual = await vi.importActual<typeof import('recharts')>('recharts');
  return {
    ...actual,
    ResponsiveContainer: ({ children }: { children: React.ReactNode }) => (
      <div style={{ width: 600, height: 260 }}>{children}</div>
    ),
  };
});

function renderDashboard(lang = 'en') {
  const store = configureStore({
    reducer: { auth: authReducer },
    preloadedState: {
      auth: {
        user: {
          id: 'staff-1',
          email: 'admin@example.org',
          full_name: 'Admin User',
          actor_type: 'staff' as const,
          preferred_language: lang,
          is_active: true,
        },
        actorType: 'staff' as const,
        isAuthenticated: true,
        isInitialized: true,
        isLoading: false,
        error: null,
        fieldErrors: {},
        organizations: [{ id: 'org-1', name: 'State Health Department', slug: 'shd', role: 'ORG_ADMIN' as const }],
        memberships: [],
        permissions: [],
        activeOrganization: { id: 'org-1', name: 'State Health Department', slug: 'shd', role: 'ORG_ADMIN' as const },
      },
    },
  });

  return render(
    <Provider store={store}>
      <I18nProvider>
        <AnalyticsDashboard />
      </I18nProvider>
    </Provider>
  );
}

const SAMPLE_ANALYTICS = {
  scope: {
    organization_id: 'org-1',
    organization_name: 'State Health Department',
    campaign_id: null,
    campaign_title: null,
    start_date: null,
    end_date: null,
  },
  delivery_metrics: {
    total_intended: 10,
    delivered_count: 8,
    failed_count: 2,
    pending_count: 0,
    delivery_success_rate: 80.0,
    denominator: 10,
    simulated_only: true,
  },
  engagement_metrics: {
    total_events: 9,
    unique_engaged_recipients: 5,
    views: 2,
    opens: 4,
    clicks: 2,
    responses: 1,
    participations: 3,
    unique_opens: 4,
    unique_clicks: 2,
    open_rate: 50.0,
    open_rate_denominator: 8,
    click_through_rate: 25.0,
    ctr_denominator: 8,
  },
  engagement_trends: [
    { date: '2026-12-08', total: 9, OPEN: 4, CLICK: 2, RESPONSE: 1, PARTICIPATION: 3, VIEW: 2 },
  ],
  channel_reach: [
    {
      channel_id: 'ch-1',
      channel_name: 'Web Broadcast',
      medium_code: 'WEB_BROADCAST',
      intended_count: 10,
      delivered_count: 8,
      failed_count: 2,
      pending_count: 0,
      delivery_success_rate: 80.0,
      open_count: 4,
      click_count: 2,
      participation_count: 3,
      response_count: 1,
      simulated: true,
    },
  ],
  language_analytics: {
    delivery_language_field: 'DeliveryRecord.delivered_language',
    feedback_language_field: 'RecipientFeedback.language',
    items: [
      {
        language: 'en',
        language_name: 'English',
        intended_deliveries: 6,
        delivered_count: 5,
        failed_count: 1,
        feedback_count: 2,
        positive_feedback: 1,
        neutral_feedback: 0,
        negative_feedback: 0,
        content_variants_count: 1,
      },
    ],
  },
  feedback_sentiment: {
    total_feedback: 4,
    by_category: { GENERAL: 1, QUESTION: 1, COMPLAINT: 1, SUGGESTION: 1 },
    sentiment: {
      completed_count: 1,
      positive: 1,
      neutral: 0,
      negative: 0,
      pending: 1,
      skipped: 1,
      failed: 1,
      coverage_pct: 25.0,
    },
  },
};

describe('AnalyticsDashboard Stage 4', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (campaignsApi.list as any).mockResolvedValue({
      count: 1,
      results: [{ id: 'camp-1', title: 'Polio Drive 2026' }],
    });
  });

  afterEach(() => {
    cleanup();
  });

  it('renders real API KPIs, channel reach, language breakdown, and partial sentiment coverage', async () => {
    (analyticsApi.getAnalytics as any).mockResolvedValue(SAMPLE_ANALYTICS);

    renderDashboard('en');

    await waitFor(() => {
      expect(screen.getByText('80%')).toBeInTheDocument();
      expect(screen.getByText('50%')).toBeInTheDocument();
      expect(screen.getByText('25%')).toBeInTheDocument();
    });

    expect(screen.getByText('Web Broadcast')).toBeInTheDocument();
    expect(screen.getByText('English (en)')).toBeInTheDocument();
    expect(screen.getByText('Analysis coverage: 25% (1/4)')).toBeInTheDocument();
    expect(screen.getByText('Pending: 1')).toBeInTheDocument();
    expect(screen.getByText('Skipped: 1')).toBeInTheDocument();
    expect(screen.getByText('Failed: 1')).toBeInTheDocument();
  });

  it('triggers filtered API query on date change and validates inverted date range', async () => {
    (analyticsApi.getAnalytics as any).mockResolvedValue(SAMPLE_ANALYTICS);

    renderDashboard('en');

    await waitFor(() => {
      expect(analyticsApi.getAnalytics).toHaveBeenCalledTimes(1);
    });

    const startInput = screen.getByLabelText('Start Date');
    const endInput = screen.getByLabelText('End Date');

    fireEvent.change(startInput, { target: { value: '2026-12-01' } });
    fireEvent.change(endInput, { target: { value: '2026-12-08' } });

    await waitFor(() => {
      expect(analyticsApi.getAnalytics).toHaveBeenLastCalledWith({
        campaignId: undefined,
        startDate: '2026-12-01',
        endDate: '2026-12-08',
      });
    });

    fireEvent.change(startInput, { target: { value: '2026-12-10' } });
    await waitFor(() => {
      expect(screen.getByText('Start date cannot be after end date.')).toBeInTheDocument();
    });
  });

  it('renders empty state when metrics are zero and error state on failure', async () => {
    (analyticsApi.getAnalytics as any).mockResolvedValueOnce({
      ...SAMPLE_ANALYTICS,
      delivery_metrics: { ...SAMPLE_ANALYTICS.delivery_metrics, total_intended: 0, delivered_count: 0, failed_count: 0, delivery_success_rate: 0, denominator: 0 },
      engagement_metrics: { ...SAMPLE_ANALYTICS.engagement_metrics, total_events: 0, open_rate: 0, open_rate_denominator: 0, click_through_rate: 0, ctr_denominator: 0 },
      feedback_sentiment: { ...SAMPLE_ANALYTICS.feedback_sentiment, total_feedback: 0 },
    });

    renderDashboard('en');
    await waitFor(() => {
      expect(screen.getByText('No Analytics Data Yet')).toBeInTheDocument();
    });

    cleanup();
    (analyticsApi.getAnalytics as any).mockRejectedValueOnce(new Error('Network fail'));
    renderDashboard('en');
    await waitFor(() => {
      expect(screen.getByText('Failed to load campaign analytics.')).toBeInTheDocument();
    });
  });

  it('renders Urdu RTL layout and localized Urdu analytics labels', async () => {
    (analyticsApi.getAnalytics as any).mockResolvedValue(SAMPLE_ANALYTICS);

    const { container } = renderDashboard('ur');

    await waitFor(() => {
      expect(screen.getByText('مہم کی کارکردگی اور شمولیت کے تجزیات')).toBeInTheDocument();
    });
    expect(container.querySelector('[dir="rtl"]')).not.toBeNull();
  });

  it('re-fetches analytics when activeOrganization changes in Redux', async () => {
    (analyticsApi.getAnalytics as any).mockResolvedValue(SAMPLE_ANALYTICS);

    const store = configureStore({
      reducer: { auth: authReducer },
      preloadedState: {
        auth: {
          user: {
            id: 'staff-1',
            email: 'admin@example.org',
            full_name: 'Admin User',
            actor_type: 'staff' as const,
            preferred_language: 'en',
            is_active: true,
          },
          actorType: 'staff' as const,
          isAuthenticated: true,
          isInitialized: true,
          isLoading: false,
          error: null,
          fieldErrors: {},
          organizations: [
            { id: 'org-1', name: 'State Health Department', slug: 'shd', role: 'ORG_ADMIN' as const },
            { id: 'org-2', name: 'State Education Council', slug: 'sec', role: 'ORG_ADMIN' as const },
          ],
          memberships: [],
          permissions: [],
          activeOrganization: { id: 'org-1', name: 'State Health Department', slug: 'shd', role: 'ORG_ADMIN' as const },
        },
      },
    });

    render(
      <Provider store={store}>
        <I18nProvider>
          <AnalyticsDashboard />
        </I18nProvider>
      </Provider>
    );

    await waitFor(() => {
      expect(analyticsApi.getAnalytics).toHaveBeenCalledTimes(1);
    });

    store.dispatch({
      type: 'auth/selectActiveOrg/fulfilled',
      payload: {
        active_organization: {
          organization_id: 'org-2',
          organization_name: 'State Education Council',
          organization_slug: 'sec',
          role: 'ORG_ADMIN',
        },
      },
    });

    await waitFor(() => {
      expect(analyticsApi.getAnalytics).toHaveBeenCalledTimes(2);
    });
  });
});
