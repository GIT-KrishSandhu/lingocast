import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { SegmentsManagement } from '../SegmentsManagement';
import { segmentsApi } from '@/api/segments';

vi.mock('@/api/segments', () => ({
  segmentsApi: {
    list: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
    preview: vi.fn(),
  },
}));

const createMockStore = () => {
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
          role: 'CAMPAIGN_MANAGER',
        },
        memberships: [],
        permissions: ['segments.manage'],
      } as any,
    },
  });
};

describe('SegmentsManagement Component', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders segments list when API returns segments', async () => {
    (segmentsApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'seg-1',
          name: 'Hindi Speakers in Maharashtra',
          description: 'Citizens in Maharashtra preferring Hindi communication',
          criteria: {
            operator: 'AND',
            conditions: [
              { field: 'state', operator: 'iexact', value: 'Maharashtra' },
              { field: 'preferred_language', operator: 'iexact', value: 'Hindi' },
            ],
          },
          matching_count: 42,
          created_at: '2026-03-01T10:00:00Z',
          updated_at: '2026-03-01T10:00:00Z',
        },
      ],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <SegmentsManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Hindi Speakers in Maharashtra')).toBeInTheDocument();
      expect(screen.getByText('Citizens in Maharashtra preferring Hindi communication')).toBeInTheDocument();
      expect(screen.getByText('42 Contacts')).toBeInTheDocument();
    });
  });

  it('renders empty state when no segments exist', async () => {
    (segmentsApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <SegmentsManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('No Saved Audience Segments')).toBeInTheDocument();
    });
  });

  it('opens segment builder modal on clicking Create Segment button and calculates preview', async () => {
    (segmentsApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });
    (segmentsApi.preview as any).mockResolvedValueOnce({
      matching_count: 15,
      sample_records: [
        {
          id: 'aud-1',
          full_name: 'Priya Sharma',
          email: 'priya@example.org',
          state: 'Maharashtra',
          preferred_language: 'Marathi',
          is_active: true,
        },
      ],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <SegmentsManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Create Segment')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Create Segment'));

    expect(screen.getByText('Create Audience Segment')).toBeInTheDocument();

    const calculatePreviewBtn = screen.getByText('Evaluate Preview');
    fireEvent.click(calculatePreviewBtn);

    await waitFor(() => {
      expect(segmentsApi.preview).toHaveBeenCalled();
      expect(screen.getByText('15 Matching Contacts')).toBeInTheDocument();
      expect(screen.getByText(/Priya Sharma/i)).toBeInTheDocument();
    });
  });
});
