import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { OrgSwitcher } from '../OrgSwitcher';

const createMockStore = (initialAuthState: Record<string, unknown>) => {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
    preloadedState: {
      auth: initialAuthState as any,
    },
  });
};

describe('OrgSwitcher Component', () => {
  it('renders static organization name when user has only 1 membership', () => {
    const store = createMockStore({
      isAuthenticated: true,
      actorType: 'staff',
      activeOrganization: {
        id: 'org-health-001',
        name: 'State Health Department',
        role: 'ORG_ADMIN',
      },
      memberships: [
        {
          organization_id: 'org-health-001',
          organization_name: 'State Health Department',
          role: 'ORG_ADMIN',
          status: 'ACTIVE',
        },
      ],
      isLoading: false,
    });

    render(
      <Provider store={store}>
        <OrgSwitcher />
      </Provider>
    );

    expect(screen.getByText('State Health Department')).toBeInTheDocument();
    expect(screen.getByText('ORG ADMIN')).toBeInTheDocument();
  });

  it('renders dropdown selector when staff has multiple memberships', () => {
    const store = createMockStore({
      isAuthenticated: true,
      actorType: 'staff',
      activeOrganization: {
        id: 'org-health-001',
        name: 'State Health Department',
        role: 'ORG_ADMIN',
      },
      memberships: [
        {
          organization_id: 'org-health-001',
          organization_name: 'State Health Department',
          role: 'ORG_ADMIN',
          status: 'ACTIVE',
        },
        {
          organization_id: 'org-edu-002',
          organization_name: 'State Education Council',
          role: 'ORG_ADMIN',
          status: 'ACTIVE',
        },
      ],
      isLoading: false,
    });

    render(
      <Provider store={store}>
        <OrgSwitcher />
      </Provider>
    );

    expect(screen.getByLabelText('Active Organization Selector')).toBeInTheDocument();
  });
});

