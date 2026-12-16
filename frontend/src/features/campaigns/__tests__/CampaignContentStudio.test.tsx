import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { CampaignContentStudio } from '../CampaignContentStudio';
import { aiApi } from '@/api/ai';
import { apiClient } from '@/api/client';

vi.mock('@/api/client', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}));

const sampleCampaign: any = {
  id: 'camp-1',
  title: 'Polio Immunization 2026',
  description: 'Statewide immunization',
  campaign_type: 'AWARENESS',
  objectives: 'Protect children',
  starts_at: '2026-04-01T09:00:00Z',
  ends_at: '2026-04-30T18:00:00Z',
  status: 'DRAFT',
};

const makeContents = (approvalStatus: string = 'DRAFT'): any[] => [
  {
    id: 'cc-en-1',
    campaign: 'camp-1',
    language: 'English',
    subject: 'Polio Advisory Notice',
    content: 'Visit your local health center for polio drops.',
    content_status: 'GENERATED',
    approval_status: approvalStatus,
    compliance_status: 'NOT_EVALUATED',
    created_at: '2026-11-29T10:00:00Z',
    updated_at: '2026-11-29T10:00:00Z',
  },
];

describe('CampaignContentStudio Component & aiApi routing', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it('normalizes legacy English content into the English filter pill and runs Inspect Quality + Tone & Reading Ease without /api/v1 double prefix', async () => {
    (apiClient.post as any)
      .mockResolvedValueOnce({
        data: {
          ...makeContents()[0],
          compliance_status: 'PASS',
          quality_score: 0.92,
          quality_metadata: { findings: [], recommendations: [] },
        },
      })
      .mockResolvedValueOnce({
        data: {
          sentiment: 'POSITIVE',
          detected_tone: 'Informative',
          urgency_level: 'MEDIUM',
          reading_ease_score: 78.4,
          reading_level: '8th Grade',
          tone_improvement_suggestions: ['Keep clear CTA'],
        },
      });

    const refreshFn = vi.fn().mockResolvedValue(undefined);
    render(
      <CampaignContentStudio
        open={true}
        onClose={vi.fn()}
        campaign={sampleCampaign}
        contents={makeContents('DRAFT')}
        onRefreshContents={refreshFn}
        availableTemplates={[]}
        onSelectTemplate={vi.fn()}
        userRole="ORG_ADMIN"
      />
    );

    expect(screen.getByText('All Languages (1)')).toBeInTheDocument();
    expect(screen.getByText('English (1)')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /inspect quality/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/campaigns/camp-1/contents/cc-en-1/evaluate/',
        { channel_type: 'EMAIL' },
        { timeout: 20000 }
      );
      expect(refreshFn).toHaveBeenCalled();
    });

    fireEvent.click(screen.getByRole('button', { name: /tone & reading ease/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/campaigns/camp-1/contents/cc-en-1/sentiment/',
        { target_tone: 'informative' },
        { timeout: 20000 }
      );
      expect(screen.getByText('78.4/100')).toBeInTheDocument();
    });
  });

  it('enforces relative /ai-tasks/ paths in aiApi and supports Demographic Adapt profiles', async () => {
    (apiClient.post as any).mockResolvedValueOnce({ data: { id: 'task-99', status: 'PENDING', task_type: 'CONTENT_GENERATION' } });

    await aiApi.createTask({
      campaign_id: 'camp-1',
      task_type: 'CONTENT_GENERATION',
      input_parameters: {
        channel_type: 'EMAIL',
        tone: 'Informative',
        length_format: 'MEDIUM',
        target_languages: ['en', 'ur'],
      },
    });
    expect(apiClient.post).toHaveBeenCalledWith(
      '/ai-tasks/',
      expect.objectContaining({ campaign_id: 'camp-1', task_type: 'CONTENT_GENERATION' })
    );

    (apiClient.post as any).mockResolvedValueOnce({
      data: { id: 'task-100', status: 'PENDING', task_type: 'PERSONALIZATION' },
    });
    render(
      <CampaignContentStudio
        open={true}
        onClose={vi.fn()}
        campaign={sampleCampaign}
        contents={makeContents('DRAFT')}
        onRefreshContents={vi.fn().mockResolvedValue(undefined)}
        availableTemplates={[]}
        onSelectTemplate={vi.fn()}
        userRole="ORG_ADMIN"
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /demographic adapt/i }));
    expect(screen.getByText(/Elderly \/ Senior Citizens \(elderly\)/)).toBeInTheDocument();

    fireEvent.mouseDown(screen.getByRole('combobox', { name: /target demographic profile/i }));
    expect(screen.getByText(/Rural Communities \(rural\)/)).toBeInTheDocument();
    expect(screen.getByText(/Urban Youth \(urban_youth\)/)).toBeInTheDocument();
    fireEvent.click(screen.getByText(/Rural Communities \(rural\)/));

    fireEvent.click(screen.getByRole('button', { name: /generate adapted variant/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/ai-tasks/',
        expect.objectContaining({
          campaign_id: 'camp-1',
          task_type: 'PERSONALIZATION',
          input_parameters: expect.objectContaining({
            demographic_name: 'rural',
            target_demographics: { profile: 'rural' },
            language: 'en',
          }),
        })
      );
    });
  });

  it('enforces two-tier approval role buttons for Specialist vs Admin and shows Send Demo Alert only when APPROVED', () => {
    const { rerender } = render(
      <CampaignContentStudio
        open={true}
        onClose={vi.fn()}
        campaign={sampleCampaign}
        contents={makeContents('DRAFT')}
        onRefreshContents={vi.fn().mockResolvedValue(undefined)}
        availableTemplates={[]}
        onSelectTemplate={vi.fn()}
        userRole="COMMUNICATION_SPECIALIST"
      />
    );

    expect(screen.getByRole('button', { name: /submit for review/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^approve$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /send demo in-app alert/i })).not.toBeInTheDocument();

    rerender(
      <CampaignContentStudio
        open={true}
        onClose={vi.fn()}
        campaign={sampleCampaign}
        contents={makeContents('PENDING_REVIEW')}
        onRefreshContents={vi.fn().mockResolvedValue(undefined)}
        availableTemplates={[]}
        onSelectTemplate={vi.fn()}
        userRole="ORG_ADMIN"
      />
    );
    expect(screen.getByRole('button', { name: /^approve$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /request revision/i })).toBeInTheDocument();

    rerender(
      <CampaignContentStudio
        open={true}
        onClose={vi.fn()}
        campaign={sampleCampaign}
        contents={makeContents('APPROVED')}
        onRefreshContents={vi.fn().mockResolvedValue(undefined)}
        availableTemplates={[]}
        onSelectTemplate={vi.fn()}
        userRole="ORG_ADMIN"
      />
    );
    expect(screen.getByRole('button', { name: /send demo in-app alert/i })).toBeInTheDocument();
  });

  it('allows editing variant subject and body in Multilingual Variants tab via PATCH', async () => {
    (apiClient.patch as any).mockResolvedValueOnce({
      data: {
        ...makeContents('DRAFT')[0],
        subject: 'Updated Polio Notice',
        content: 'Updated message body for citizens.',
      },
    });
    const refreshFn = vi.fn().mockResolvedValue(undefined);

    render(
      <CampaignContentStudio
        open={true}
        onClose={vi.fn()}
        campaign={sampleCampaign}
        contents={makeContents('DRAFT')}
        onRefreshContents={refreshFn}
        availableTemplates={[]}
        onSelectTemplate={vi.fn()}
        userRole="COMMUNICATION_SPECIALIST"
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /^edit$/i }));
    expect(screen.getByText(/Edit Variant/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Subject \/ Headline/i), {
      target: { value: 'Updated Polio Notice' },
    });
    fireEvent.change(screen.getByLabelText(/Message Body/i), {
      target: { value: 'Updated message body for citizens.' },
    });

    fireEvent.click(screen.getByRole('button', { name: /save changes/i }));

    await waitFor(() => {
      expect(apiClient.patch).toHaveBeenCalledWith(
        '/campaigns/camp-1/contents/cc-en-1/',
        {
          subject: 'Updated Polio Notice',
          content: 'Updated message body for citizens.',
        }
      );
      expect(refreshFn).toHaveBeenCalled();
    });
  });
});
