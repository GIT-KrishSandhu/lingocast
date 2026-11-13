import { describe, it, expect, beforeEach, vi } from 'vitest';
import authReducer, {
  clearAuthErrors,
  forceLogout,
  loginThunk,
  registerRecipientThunk,
  selectActiveOrgThunk,
} from '../authSlice';

vi.mock('@/api/auth', () => ({
  authApi: {
    login: vi.fn(),
    registerRecipient: vi.fn(),
    logout: vi.fn(),
    refreshToken: vi.fn(),
    getMe: vi.fn(),
    selectActiveOrganization: vi.fn(),
  },
}));

describe('authSlice reducer and actions', () => {
  const initialAuthState = {
    isAuthenticated: false,
    isInitialized: false,
    isLoading: false,
    actorType: null,
    user: null,
    activeOrganization: null,
    memberships: [],
    permissions: [],
    error: null,
    fieldErrors: null,
  };

  beforeEach(() => {
    sessionStorage.clear();
    vi.clearAllMocks();
  });

  it('handles initial state', () => {
    expect(authReducer(undefined, { type: 'unknown' })).toEqual(initialAuthState);
  });

  it('clears auth errors on clearAuthErrors action', () => {
    const stateWithErrors = {
      ...initialAuthState,
      error: 'Invalid credentials',
      fieldErrors: { email: ['Invalid email'] },
    };
    const nextState = authReducer(stateWithErrors, clearAuthErrors());
    expect(nextState.error).toBeNull();
    expect(nextState.fieldErrors).toBeNull();
  });

  it('clears all state on forceLogout', () => {
    const loggedInState = {
      ...initialAuthState,
      isAuthenticated: true,
      actorType: 'staff' as const,
      user: { id: 'usr-1', email: 'test@example.com', full_name: 'Test', is_active: true },
    };
    const nextState = authReducer(loggedInState, forceLogout());
    expect(nextState.isAuthenticated).toBe(false);
    expect(nextState.user).toBeNull();
    expect(nextState.actorType).toBeNull();
  });

  it('updates state when loginThunk fulfills for staff user', () => {
    const mockStaffResponse = {
      access: 'mock-access-token',
      refresh: 'mock-refresh-token',
      actor_type: 'staff' as const,
      user: { id: 'usr-admin', email: 'admin@example.org', full_name: 'Admin User', is_active: true },
      memberships: [
        {
          organization_id: 'org-1',
          organization_name: 'Health Dept',
          role: 'ORG_ADMIN' as const,
          status: 'ACTIVE' as const,
        },
      ],
    };

    const action = { type: loginThunk.fulfilled.type, payload: mockStaffResponse };
    const nextState = authReducer(initialAuthState, action);

    expect(nextState.isAuthenticated).toBe(true);
    expect(nextState.actorType).toBe('staff');
    expect(nextState.user?.email).toBe('admin@example.org');
    expect(nextState.activeOrganization?.id).toBe('org-1');
    expect(nextState.activeOrganization?.role).toBe('ORG_ADMIN');
    expect(nextState.permissions).toContain('org.admin');
    expect(nextState.permissions).toContain('team.manage');
  });

  it('updates state when loginThunk fulfills for recipient user', () => {
    const mockRecipientResponse = {
      access: 'mock-access-token',
      refresh: 'mock-refresh-token',
      actor_type: 'recipient' as const,
      user: {
        id: 'rcp-1',
        email: 'citizen@example.org',
        full_name: 'Citizen',
        preferred_language: 'Hindi',
        is_active: true,
      },
    };

    const action = { type: loginThunk.fulfilled.type, payload: mockRecipientResponse };
    const nextState = authReducer(initialAuthState, action);

    expect(nextState.isAuthenticated).toBe(true);
    expect(nextState.actorType).toBe('recipient');
    expect(nextState.activeOrganization).toBeNull();
    expect(nextState.memberships).toEqual([]);
    expect(nextState.permissions).toContain('portal.read');
  });

  it('captures errors when loginThunk rejects', () => {
    const action = {
      type: loginThunk.rejected.type,
      payload: { detail: 'Invalid credentials provided', field_errors: { password: ['Incorrect password'] } },
    };
    const nextState = authReducer(initialAuthState, action);

    expect(nextState.isAuthenticated).toBe(false);
    expect(nextState.error).toBe('Invalid credentials provided');
    expect(nextState.fieldErrors?.password).toEqual(['Incorrect password']);
  });

  it('updates state when registerRecipientThunk fulfills', () => {
    const mockRegisterResponse = {
      access: 'mock-access-token',
      refresh: 'mock-refresh-token',
      actor_type: 'recipient' as const,
      user: {
        id: 'rcp-new',
        email: 'newcitizen@example.org',
        full_name: 'New Citizen',
        preferred_language: 'Tamil',
        is_active: true,
      },
    };

    const action = { type: registerRecipientThunk.fulfilled.type, payload: mockRegisterResponse };
    const nextState = authReducer(initialAuthState, action);

    expect(nextState.isAuthenticated).toBe(true);
    expect(nextState.actorType).toBe('recipient');
    expect(nextState.user?.email).toBe('newcitizen@example.org');
    expect(nextState.permissions).toContain('portal.read');
  });

  it('switches active organization and updates permissions', () => {
    const stateWithMultipleMemberships = {
      ...initialAuthState,
      isAuthenticated: true,
      actorType: 'staff' as const,
      activeOrganization: {
        id: 'org-1',
        name: 'Health Dept',
        role: 'ORG_ADMIN' as const,
      },
      memberships: [
        {
          organization_id: 'org-1',
          organization_name: 'Health Dept',
          role: 'ORG_ADMIN' as const,
          status: 'ACTIVE' as const,
        },
        {
          organization_id: 'org-2',
          organization_name: 'Education Dept',
          role: 'COMMUNICATION_SPECIALIST' as const,
          status: 'ACTIVE' as const,
        },
      ],
      permissions: ['org.admin', 'team.manage'],
    };

    const newActiveOrg = {
      id: 'org-2',
      name: 'Education Dept',
      role: 'COMMUNICATION_SPECIALIST' as const,
    };

    const action = { type: selectActiveOrgThunk.fulfilled.type, payload: newActiveOrg };
    const nextState = authReducer(stateWithMultipleMemberships, action);

    expect(nextState.activeOrganization?.id).toBe('org-2');
    expect(nextState.activeOrganization?.role).toBe('COMMUNICATION_SPECIALIST');
    expect(nextState.permissions).toContain('templates.manage');
    expect(nextState.permissions).not.toContain('org.admin');
    expect(nextState.permissions).not.toContain('team.manage');
  });
});
