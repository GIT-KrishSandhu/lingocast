import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { AudienceManagement } from '../AudienceManagement';
import { audienceApi } from '@/api/audience';

vi.mock('@/api/audience', () => ({
  audienceApi: {
    list: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    toggleStatus: vi.fn(),
    delete: vi.fn(),
    importCsv: vi.fn(),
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
          role: 'ORG_ADMIN',
        },
        memberships: [],
        permissions: ['audience.manage'],
      } as any,
    },
  });
};

describe('AudienceManagement Component', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders table with audience records when API returns data', async () => {
    (audienceApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'aud-1',
          full_name: 'Aarav Sharma',
          email: 'aarav@example.org',
          phone: '+919876543210',
          city: 'Mumbai',
          state: 'Maharashtra',
          preferred_language: 'Hindi',
          is_active: true,
          recipient: 'rcp-1',
          recipient_email: 'aarav@example.org',
        },
      ],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <AudienceManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Aarav Sharma')).toBeInTheDocument();
      expect(screen.getByText('aarav@example.org')).toBeInTheDocument();
      expect(screen.getByText('Linked Citizen')).toBeInTheDocument();
    });
  });

  it('renders empty state when no audience records exist', async () => {
    (audienceApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <AudienceManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('No Audience Records Found')).toBeInTheDocument();
    });
  });

  it('opens add contact dialog when clicking Add Contact button', async () => {
    (audienceApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <AudienceManagement />
        </MemoryRouter>
      </Provider>
    );

    const addBtn = await screen.findByRole('button', { name: /Add Contact/i });
    fireEvent.click(addBtn);

    expect(screen.getByText('Add New Audience Contact')).toBeInTheDocument();
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
  });

  it('opens import CSV dialog when clicking Import CSV button', async () => {
    (audienceApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <AudienceManagement />
        </MemoryRouter>
      </Provider>
    );

    const importBtn = await screen.findByRole('button', { name: /Import CSV/i });
    fireEvent.click(importBtn);

    expect(screen.getByText('Import Audience Contacts from CSV')).toBeInTheDocument();
  });
});

