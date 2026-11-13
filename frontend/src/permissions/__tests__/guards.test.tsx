import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { StaffGuard, RecipientGuard, RoleGuard } from '../guards';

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

describe('Route Guards', () => {
  describe('StaffGuard', () => {
    it('redirects unauthenticated user to /login', () => {
      const store = createMockStore({
        isAuthenticated: false,
        isInitialized: true,
        actorType: null,
      });

      render(
        <Provider store={store}>
          <MemoryRouter initialEntries={['/app/dashboard']}>
            <Routes>
              <Route
                path="/app/dashboard"
                element={
                  <StaffGuard>
                    <div>Staff Workspace Content</div>
                  </StaffGuard>
                }
              />
              <Route path="/login" element={<div>Login Page</div>} />
            </Routes>
          </MemoryRouter>
        </Provider>
      );

      expect(screen.getByText('Login Page')).toBeInTheDocument();
      expect(screen.queryByText('Staff Workspace Content')).not.toBeInTheDocument();
    });

    it('redirects recipient user to /portal', () => {
      const store = createMockStore({
        isAuthenticated: true,
        isInitialized: true,
        actorType: 'recipient',
      });

      render(
        <Provider store={store}>
          <MemoryRouter initialEntries={['/app/dashboard']}>
            <Routes>
              <Route
                path="/app/dashboard"
                element={
                  <StaffGuard>
                    <div>Staff Workspace Content</div>
                  </StaffGuard>
                }
              />
              <Route path="/portal" element={<div>Recipient Portal Content</div>} />
            </Routes>
          </MemoryRouter>
        </Provider>
      );

      expect(screen.getByText('Recipient Portal Content')).toBeInTheDocument();
      expect(screen.queryByText('Staff Workspace Content')).not.toBeInTheDocument();
    });

    it('renders children for authenticated staff user', () => {
      const store = createMockStore({
        isAuthenticated: true,
        isInitialized: true,
        actorType: 'staff',
        activeOrganization: { id: 'org-1', name: 'Org', role: 'ORG_ADMIN' },
      });

      render(
        <Provider store={store}>
          <MemoryRouter initialEntries={['/app/dashboard']}>
            <Routes>
              <Route
                path="/app/dashboard"
                element={
                  <StaffGuard>
                    <div>Staff Workspace Content</div>
                  </StaffGuard>
                }
              />
            </Routes>
          </MemoryRouter>
        </Provider>
      );

      expect(screen.getByText('Staff Workspace Content')).toBeInTheDocument();
    });
  });

  describe('RecipientGuard', () => {
    it('redirects staff user to /app/dashboard', () => {
      const store = createMockStore({
        isAuthenticated: true,
        isInitialized: true,
        actorType: 'staff',
      });

      render(
        <Provider store={store}>
          <MemoryRouter initialEntries={['/portal']}>
            <Routes>
              <Route
                path="/portal"
                element={
                  <RecipientGuard>
                    <div>Recipient Portal</div>
                  </RecipientGuard>
                }
              />
              <Route path="/app/dashboard" element={<div>Staff Dashboard</div>} />
            </Routes>
          </MemoryRouter>
        </Provider>
      );

      expect(screen.getByText('Staff Dashboard')).toBeInTheDocument();
      expect(screen.queryByText('Recipient Portal')).not.toBeInTheDocument();
    });
  });

  describe('RoleGuard', () => {
    it('shows Access Restricted when staff role is not in allowedRoles', () => {
      const store = createMockStore({
        isAuthenticated: true,
        isInitialized: true,
        actorType: 'staff',
        activeOrganization: {
          id: 'org-1',
          name: 'Org',
          role: 'COMMUNICATION_SPECIALIST',
        },
        permissions: ['templates.manage'],
      });

      render(
        <Provider store={store}>
          <MemoryRouter initialEntries={['/app/team']}>
            <Routes>
              <Route
                path="/app/team"
                element={
                  <RoleGuard allowedRoles={['ORG_ADMIN']}>
                    <div>Admin Team Management Content</div>
                  </RoleGuard>
                }
              />
            </Routes>
          </MemoryRouter>
        </Provider>
      );

      expect(screen.getByText('Access Restricted')).toBeInTheDocument();
      expect(screen.queryByText('Admin Team Management Content')).not.toBeInTheDocument();
    });

    it('renders content when staff role is in allowedRoles', () => {
      const store = createMockStore({
        isAuthenticated: true,
        isInitialized: true,
        actorType: 'staff',
        activeOrganization: {
          id: 'org-1',
          name: 'Org',
          role: 'ORG_ADMIN',
        },
        permissions: ['org.admin', 'team.manage'],
      });

      render(
        <Provider store={store}>
          <MemoryRouter initialEntries={['/app/team']}>
            <Routes>
              <Route
                path="/app/team"
                element={
                  <RoleGuard allowedRoles={['ORG_ADMIN']}>
                    <div>Admin Team Management Content</div>
                  </RoleGuard>
                }
              />
            </Routes>
          </MemoryRouter>
        </Provider>
      );

      expect(screen.getByText('Admin Team Management Content')).toBeInTheDocument();
    });
  });
});

