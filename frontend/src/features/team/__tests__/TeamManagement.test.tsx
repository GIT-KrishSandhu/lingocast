import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { MemoryRouter } from 'react-router-dom';
import authReducer from '@/features/auth/authSlice';
import { TeamManagement } from '../TeamManagement';
import { organizationsApi } from '@/api/organizations';

vi.mock('@/api/organizations', () => ({
  organizationsApi: {
    listStaff: vi.fn(),
    provisionStaff: vi.fn(),
    updateStaff: vi.fn(),
  },
}));

const createMockStore = (role: 'ORG_ADMIN' | 'CAMPAIGN_MANAGER' = 'ORG_ADMIN') => {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
    preloadedState: {
      auth: {
        isAuthenticated: true,
        actorType: 'staff',
        user: {
          id: 'usr-admin-01',
          email: 'admin@example.org',
          full_name: 'Dr. Anita Roy',
          is_active: true,
        },
        activeOrganization: {
          id: 'org-health-001',
          name: 'State Health Department',
          role,
        },
        memberships: [],
        permissions: ['org.admin', 'team.manage'],
        isLoading: false,
        error: null,
        fieldErrors: null,
      } as any,
    },
  });
};

describe('TeamManagement Component', () => {
  it('renders staff list and summary metrics without meta text', async () => {
    vi.mocked(organizationsApi.listStaff).mockResolvedValue([
      {
        id: 'usr-admin-01',
        membership_id: 'mem-admin-01',
        email: 'admin@example.org',
        full_name: 'Dr. Anita Roy',
        is_active: true,
        role: 'ORG_ADMIN',
        status: 'ACTIVE',
        created_at: '2026-01-15T10:00:00Z',
      },
      {
        id: 'usr-manager-02',
        membership_id: 'mem-mgr-01',
        email: 'manager@example.org',
        full_name: 'Rajesh Sharma',
        is_active: true,
        role: 'CAMPAIGN_MANAGER',
        status: 'ACTIVE',
        created_at: '2026-01-16T11:30:00Z',
      },
    ]);

    const store = createMockStore('ORG_ADMIN');

    render(
      <Provider store={store}>
        <MemoryRouter>
          <TeamManagement />
        </MemoryRouter>
      </Provider>
    );

    // Header and action
    expect(screen.getByText('Team & Access Control')).toBeInTheDocument();
    expect(screen.getByText('Add Staff Member')).toBeInTheDocument();

    // Verify staff members are rendered
    await waitFor(() => {
      expect(screen.getByText(/Dr\. Anita Roy/)).toBeInTheDocument();
      expect(screen.getByText('Rajesh Sharma')).toBeInTheDocument();
    });

    // Ensure NO meta wording exists on the rendered page
    expect(screen.queryByText(/milestone/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/task 2/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/ready for backend/i)).not.toBeInTheDocument();
  });
});
