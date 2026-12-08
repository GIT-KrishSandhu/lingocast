import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { I18nProvider } from '@/i18n';
import { CommunicationsShell } from '../CommunicationsShell';
import { portalApi } from '@/api/portal';

vi.mock('@/api/portal', () => ({
  portalApi: {
    getCommunications: vi.fn(),
    markCommunicationRead: vi.fn(),
    recordEngagement: vi.fn(),
    getFeedback: vi.fn(),
    submitFeedback: vi.fn(),
  },
}));

function renderWithLanguage(lang = 'en') {
  const store = configureStore({
    reducer: { auth: authReducer },
    preloadedState: {
      auth: {
        user: {
          id: 'rec-1',
          email: 'citizen@example.org',
          full_name: 'Vikram Seth',
          actor_type: 'recipient' as const,
          preferred_language: lang,
          phone_number: '',
          is_active: true,
        },
        actorType: 'recipient' as const,
        isAuthenticated: true,
        isInitialized: true,
        isLoading: false,
        error: null,
        fieldErrors: {},
        organizations: [],
        memberships: [],
        permissions: [],
        activeOrganization: null,
      },
    },
  });

  return render(
    <Provider store={store}>
      <I18nProvider>
        <CommunicationsShell />
      </I18nProvider>
    </Provider>
  );
}

const SAMPLE_COMM = {
  id: 'del-1',
  campaign_id: 'camp-1',
  campaign_title: 'Polio Immunization 2026',
  campaign_type: 'AWARENESS',
  organization_name: 'State Health Department',
  channel_medium: 'WEB_BROADCAST',
  subject: 'Polio Vaccination Camp',
  body: 'Bring children under 5 this Sunday.',
  language: 'en',
  language_name: 'English',
  recipient_preferred_language: 'en',
  recipient_preferred_language_name: 'English',
  is_preferred_language_match: true,
  available_approved_languages: ['en', 'ur'],
  status: 'DELIVERED',
  sent_at: '2026-12-08T10:00:00Z',
  read_at: null,
};

describe('CommunicationsShell Stage 3 Engagement & Feedback', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it('records acknowledgement engagement and submits feedback with sentiment display', async () => {
    (portalApi.getCommunications as any).mockResolvedValue({
      count: 1,
      unread_count: 1,
      results: [SAMPLE_COMM],
    });
    (portalApi.getFeedback as any).mockResolvedValue({ count: 0, results: [] });
    (portalApi.recordEngagement as any).mockResolvedValue({ id: 'eng-1', event_type: 'PARTICIPATION' });
    (portalApi.submitFeedback as any).mockResolvedValue({
      id: 'fb-1',
      organization: 'org-1',
      organization_name: 'State Health Department',
      campaign: 'camp-1',
      campaign_title: 'Polio Immunization 2026',
      delivery_record: 'del-1',
      legacy_delivery_record: null,
      category: 'SUGGESTION',
      comment: 'Very helpful health alert!',
      language: 'en',
      analysis: {
        id: 'an-1',
        status: 'COMPLETED',
        sentiment_label: 'POSITIVE',
        sentiment_score: 0.6,
        detected_tone: 'empathetic',
        urgency_level: 'LOW',
        error_message: '',
        attempt_count: 1,
        analyzed_at: '2026-12-08T10:01:00Z',
        updated_at: '2026-12-08T10:01:00Z',
      },
      created_at: '2026-12-08T10:00:30Z',
      updated_at: '2026-12-08T10:01:00Z',
    });

    renderWithLanguage('en');

    await waitFor(() => {
      expect(screen.getByText('Polio Vaccination Camp')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Acknowledge' }));
    await waitFor(() => {
      expect(portalApi.recordEngagement).toHaveBeenCalledWith(
        expect.objectContaining({
          event_type: 'PARTICIPATION',
          delivery_id: 'del-1',
          dedup_key: 'participate:del-1',
        })
      );
      expect(screen.getByRole('button', { name: 'Acknowledged' })).toBeDisabled();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Share Feedback' }));
    expect(screen.getByText('Share Campaign Feedback')).toBeInTheDocument();

    const commentBox = screen.getByLabelText('Comments (Optional)');
    fireEvent.change(commentBox, { target: { value: 'Very helpful health alert!' } });
    fireEvent.click(screen.getByRole('button', { name: 'Submit Feedback' }));

    await waitFor(() => {
      expect(portalApi.submitFeedback).toHaveBeenCalledWith(
        expect.objectContaining({
          category: 'GENERAL',
          comment: 'Very helpful health alert!',
          delivery_id: 'del-1',
          campaign_id: 'camp-1',
        })
      );
      expect(screen.getByText('Thank you! Your feedback has been submitted.')).toBeInTheDocument();
      expect(screen.getByText('Sentiment: Positive')).toBeInTheDocument();
    });
  });

  it('displays error message when feedback submission fails', async () => {
    (portalApi.getCommunications as any).mockResolvedValue({
      count: 1,
      unread_count: 1,
      results: [SAMPLE_COMM],
    });
    (portalApi.getFeedback as any).mockResolvedValue({ count: 0, results: [] });
    (portalApi.submitFeedback as any).mockRejectedValue({
      response: { data: { detail: 'You are not entitled to submit feedback for this campaign.' } },
    });

    renderWithLanguage('en');

    await waitFor(() => {
      expect(screen.getByText('Polio Vaccination Camp')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Share Feedback' }));
    fireEvent.click(screen.getByRole('button', { name: 'Submit Feedback' }));

    await waitFor(() => {
      expect(screen.getByText('You are not entitled to submit feedback for this campaign.')).toBeInTheDocument();
    });
  });

  it('renders Urdu RTL labels and dir="rtl" cleanly', async () => {
    (portalApi.getCommunications as any).mockResolvedValue({
      count: 1,
      unread_count: 1,
      results: [{ ...SAMPLE_COMM, language: 'ur' }],
    });
    (portalApi.getFeedback as any).mockResolvedValue({ count: 0, results: [] });

    const { container } = renderWithLanguage('ur');

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'رائے دیں' })).toBeInTheDocument();
    });
    expect(container.querySelector('[dir="rtl"]')).not.toBeNull();
  });

  it('initializes persisted Acknowledged state from API response on load', async () => {
    (portalApi.getCommunications as any).mockResolvedValue({
      count: 1,
      unread_count: 0,
      results: [{ ...SAMPLE_COMM, read_at: '2026-12-08T10:05:00Z', is_acknowledged: true }],
    });
    (portalApi.getFeedback as any).mockResolvedValue({ count: 0, results: [] });

    renderWithLanguage('en');

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Acknowledged' })).toBeDisabled();
    });
  });
});
