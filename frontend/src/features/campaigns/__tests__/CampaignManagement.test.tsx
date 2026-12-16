import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { CampaignManagement } from '../CampaignManagement';
import { campaignsApi } from '@/api/campaigns';
import { segmentsApi } from '@/api/segments';
import { organizationsApi } from '@/api/organizations';

vi.mock('@/api/campaigns', () => ({
  campaignsApi: {
    list: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
    submitForReview: vi.fn(),
    approve: vi.fn(),
    reject: vi.fn(),
    assignStaff: vi.fn(),
    unassignStaff: vi.fn(),
    listAssignableStaff: vi.fn(),
  },
}));

vi.mock('@/api/segments', () => ({
  segmentsApi: {
    list: vi.fn(),
  },
}));

vi.mock('@/api/organizations', () => ({
  organizationsApi: {
    listStaff: vi.fn(),
  },
}));

const createMockStore = (role: 'ORG_ADMIN' | 'CAMPAIGN_MANAGER' | 'COMMUNICATION_SPECIALIST') => {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
    preloadedState: {
      auth: {
        isAuthenticated: true,
        actorType: 'staff',
        activeOrganization: {
          id: 'org-health-001',
          name: 'State Health Department',
          role: role,
        },
        memberships: [],
        permissions: ['campaigns.manage'],
      } as any,
    },
  });
};

describe('CampaignManagement Component', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (segmentsApi.list as any).mockResolvedValue({ count: 0, results: [] });
    (campaignsApi.listAssignableStaff as any).mockResolvedValue([]);
    (organizationsApi.listStaff as any).mockResolvedValue([]);
  });

  it('renders campaigns list with category, status, and reach metrics', async () => {
    (campaignsApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'camp-1',
          title: 'Polio Immunization Drive 2026',
          description: 'Statewide rural immunization outreach',
          campaign_type: 'AWARENESS',
          objectives: 'Reach 50,000 households',
          starts_at: '2026-04-01T09:00:00Z',
          ends_at: '2026-04-30T18:00:00Z',
          status: 'DRAFT',
          created_by_membership: 'mem-1',
          created_by_name: 'Dr. Rao',
          approved_by_membership: null,
          rejection_reason: '',
          reviewed_at: null,
          segments: [
            { id: 'seg-1', name: 'Maharashtra Youth', description: '', matching_count: 500 },
          ],
          assignments: [],
          created_at: '2026-03-01T10:00:00Z',
          updated_at: '2026-03-01T10:00:00Z',
        },
      ],
    });

    render(
      <Provider store={createMockStore('CAMPAIGN_MANAGER')}>
        <MemoryRouter>
          <CampaignManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Polio Immunization Drive 2026')).toBeInTheDocument();
      expect(screen.getByText('Public Awareness Drive')).toBeInTheDocument();
      expect(screen.getByText('DRAFT')).toBeInTheDocument();
      expect(screen.getByText('Estimated Reach: 500 Citizens')).toBeInTheDocument();
    });
  });

  it('renders empty state when no campaigns are scheduled', async () => {
    (campaignsApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });

    render(
      <Provider store={createMockStore('CAMPAIGN_MANAGER')}>
        <MemoryRouter>
          <CampaignManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('No Campaigns Found')).toBeInTheDocument();
      expect(screen.getByText('Draft First Campaign')).toBeInTheDocument();
    });
  });

  it('allows Campaign Manager to submit a draft campaign for review', async () => {
    (campaignsApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'camp-1',
          title: 'Emergency Dengue Advisory',
          campaign_type: 'EMERGENCY',
          status: 'DRAFT',
          created_by_name: 'Aarav Patel',
          segments: [],
          assignments: [],
          created_at: '2026-03-01T10:00:00Z',
        },
      ],
    });
    (campaignsApi.submitForReview as any).mockResolvedValueOnce({});
    (campaignsApi.list as any).mockResolvedValueOnce({ count: 1, results: [] });

    render(
      <Provider store={createMockStore('CAMPAIGN_MANAGER')}>
        <MemoryRouter>
          <CampaignManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Submit for Review')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Submit for Review'));

    await waitFor(() => {
      expect(campaignsApi.submitForReview).toHaveBeenCalledWith('camp-1');
    });
  });

  it('allows Org Admin to review and approve an IN_REVIEW campaign', async () => {
    (campaignsApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'camp-2',
          title: 'Annual Health Awareness',
          campaign_type: 'AWARENESS',
          status: 'IN_REVIEW',
          created_by_name: 'Aarav Patel',
          segments: [],
          assignments: [],
          created_at: '2026-03-01T10:00:00Z',
        },
      ],
    });
    (campaignsApi.approve as any).mockResolvedValueOnce({});
    (campaignsApi.list as any).mockResolvedValueOnce({ count: 1, results: [] });

    render(
      <Provider store={createMockStore('ORG_ADMIN')}>
        <MemoryRouter>
          <CampaignManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Review & Decide')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Review & Decide'));

    expect(screen.getByText('Campaign Review & Approval')).toBeInTheDocument();
    expect(screen.getByText('Approve Campaign')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Approve Campaign'));

    await waitFor(() => {
      expect(campaignsApi.approve).toHaveBeenCalledWith('camp-2');
    });
  });

  it('loads assigned campaigns for Communication Specialist without calling restricted segments/staff endpoints', async () => {
    (campaignsApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'camp-spec-1',
          title: 'Statewide Polio Immunization Campaign 2026',
          campaign_type: 'AWARENESS',
          status: 'DRAFT',
          created_by_name: 'Dr. Anita Roy',
          segments: [],
          assignments: [],
          created_at: '2026-03-01T10:00:00Z',
        },
      ],
    });

    render(
      <Provider store={createMockStore('COMMUNICATION_SPECIALIST')}>
        <MemoryRouter>
          <CampaignManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Statewide Polio Immunization Campaign 2026')).toBeInTheDocument();
    });
    expect(segmentsApi.list).not.toHaveBeenCalled();
    expect(campaignsApi.listAssignableStaff).not.toHaveBeenCalled();
  });

  it('allows Campaign Manager to list assignable staff and assign using membership_id rather than user id', async () => {
    (campaignsApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'camp-mgr-1',
          title: 'Monsoon Water Safety',
          campaign_type: 'AWARENESS',
          status: 'DRAFT',
          created_by_name: 'Manager',
          segments: [],
          assignments: [],
          created_at: '2026-03-01T10:00:00Z',
        },
      ],
    });
    (segmentsApi.list as any).mockResolvedValueOnce({ count: 0, results: [] });
    (campaignsApi.listAssignableStaff as any).mockResolvedValueOnce([
      {
        id: 'user-spec-999',
        membership_id: 'mem-spec-111',
        email: 'specialist@example.org',
        full_name: 'Priya Specialist',
        is_active: true,
        role: 'COMMUNICATION_SPECIALIST',
        status: 'ACTIVE',
      },
    ]);
    (campaignsApi.assignStaff as any).mockResolvedValueOnce(undefined);

    render(
      <Provider store={createMockStore('CAMPAIGN_MANAGER')}>
        <MemoryRouter>
          <CampaignManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Monsoon Water Safety')).toBeInTheDocument();
    });
    expect(campaignsApi.listAssignableStaff).toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: /Assign/i }));
    expect(screen.getByText('Priya Specialist')).toBeInTheDocument();

    const assignButtons = screen.getAllByRole('button', { name: /^Assign$/i });
    fireEvent.click(assignButtons[assignButtons.length - 1]);

    await waitFor(() => {
      expect(campaignsApi.assignStaff).toHaveBeenCalledWith('camp-mgr-1', 'mem-spec-111');
    });
  });
});

