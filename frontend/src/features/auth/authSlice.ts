import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import {
  ActorType,
  StaffUser,
  RecipientUser,
  OrganizationMembership,
  ActiveOrganizationContext,
  LoginRequest,
  RegisterRecipientRequest,
  LoginResponse,
  MeResponse,
} from '@/types/auth';
import { authApi } from '@/api/auth';
import { setAccessToken, setActiveOrgHeader } from '@/api/client';
import axios from 'axios';

interface AuthState {
  isAuthenticated: boolean;
  isInitialized: boolean;
  isLoading: boolean;
  actorType: ActorType | null;
  user: StaffUser | RecipientUser | null;
  activeOrganization: ActiveOrganizationContext | null;
  memberships: OrganizationMembership[];
  permissions: string[];
  error: string | null;
  fieldErrors: Record<string, string[]> | null;
}

const initialState: AuthState = {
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

// Async Thunks
export const loginThunk = createAsyncThunk<
  LoginResponse,
  LoginRequest,
  { rejectValue: { detail: string; field_errors?: Record<string, string[]> } }
>('auth/login', async (credentials, { rejectWithValue }) => {
  try {
    const data = await authApi.login(credentials);
    setAccessToken(data.access);
    sessionStorage.setItem('refresh_token', data.refresh);

    if (data.actor_type === 'staff' && data.memberships && data.memberships.length > 0) {
      const defaultOrg = data.memberships[0];
      setActiveOrgHeader(defaultOrg.organization_id);
    }
    return data;
  } catch (err: unknown) {
    if (axios.isAxiosError(err) && err.response) {
      return rejectWithValue(
        err.response.data || { detail: 'Login failed. Please check your credentials.' }
      );
    }
    return rejectWithValue({ detail: 'An unexpected network error occurred.' });
  }
});

export const registerRecipientThunk = createAsyncThunk<
  LoginResponse,
  RegisterRecipientRequest,
  { rejectValue: { detail: string; field_errors?: Record<string, string[]> } }
>('auth/registerRecipient', async (formValues, { rejectWithValue }) => {
  try {
    const data = await authApi.registerRecipient(formValues);
    setAccessToken(data.access);
    sessionStorage.setItem('refresh_token', data.refresh);
    return data;
  } catch (err: unknown) {
    if (axios.isAxiosError(err) && err.response) {
      return rejectWithValue(
        err.response.data || { detail: 'Registration failed. Please verify your details.' }
      );
    }
    return rejectWithValue({ detail: 'An unexpected network error occurred.' });
  }
});

export const logoutThunk = createAsyncThunk('auth/logout', async () => {
  try {
    await authApi.logout();
  } catch {
    // Ignore error on logout endpoint and clear client state regardless
  } finally {
    setAccessToken(null);
    setActiveOrgHeader(null);
    sessionStorage.removeItem('refresh_token');
  }
});

export const bootstrapSessionThunk = createAsyncThunk(
  'auth/bootstrapSession',
  async (_, { rejectWithValue }) => {
    const storedRefreshToken = sessionStorage.getItem('refresh_token');
    if (!storedRefreshToken) {
      return rejectWithValue('No stored session');
    }

    try {
      // 1. Refresh access token
      const refreshRes = await authApi.refreshToken({ refresh: storedRefreshToken });
      setAccessToken(refreshRes.access);
      if (refreshRes.refresh) {
        sessionStorage.setItem('refresh_token', refreshRes.refresh);
      }

      // 2. Fetch authenticated profile
      const me: MeResponse = await authApi.getMe();
      if (me.active_organization) {
        setActiveOrgHeader(me.active_organization.id);
      }
      return me;
    } catch {
      setAccessToken(null);
      setActiveOrgHeader(null);
      sessionStorage.removeItem('refresh_token');
      return rejectWithValue('Session expired');
    }
  }
);

export const selectActiveOrgThunk = createAsyncThunk<
  ActiveOrganizationContext,
  string,
  { rejectValue: { detail: string } }
>('auth/selectActiveOrg', async (orgId, { getState, rejectWithValue }) => {
  try {
    const state = getState() as { auth: AuthState };
    const matchingMembership = state.auth.memberships.find((m) => m.organization_id === orgId);
    if (!matchingMembership) {
      return rejectWithValue({ detail: 'No authorized membership found for this organization.' });
    }

    const response = await authApi.selectActiveOrganization({ organization_id: orgId });
    setActiveOrgHeader(response.active_organization.id);
    return response.active_organization;
  } catch (err: unknown) {
    if (axios.isAxiosError(err) && err.response) {
      return rejectWithValue(
        err.response.data || { detail: 'Failed to switch organization.' }
      );
    }
    return rejectWithValue({ detail: 'Failed to switch organization.' });
  }
});

export const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    clearAuthErrors: (state) => {
      state.error = null;
      state.fieldErrors = null;
    },
    updateUser: (state, action: PayloadAction<StaffUser | RecipientUser>) => {
      state.user = action.payload;
    },
    forceLogout: (state) => {
      state.isAuthenticated = false;
      state.actorType = null;
      state.user = null;
      state.activeOrganization = null;
      state.memberships = [];
      state.permissions = [];
      state.error = null;
      state.fieldErrors = null;
      setAccessToken(null);
      setActiveOrgHeader(null);
      sessionStorage.removeItem('refresh_token');
    },
  },
  extraReducers: (builder) => {
    // Login
    builder
      .addCase(loginThunk.pending, (state) => {
        state.isLoading = true;
        state.error = null;
        state.fieldErrors = null;
      })
      .addCase(loginThunk.fulfilled, (state, action: PayloadAction<LoginResponse>) => {
        state.isLoading = false;
        state.isAuthenticated = true;
        state.actorType = action.payload.actor_type;
        state.user = action.payload.user;
        state.memberships = action.payload.memberships || [];
        if (action.payload.actor_type === 'staff' && action.payload.memberships?.length) {
          const firstOrg = action.payload.memberships[0];
          state.activeOrganization = {
            id: firstOrg.organization_id,
            name: firstOrg.organization_name,
            role: firstOrg.role,
          };
          state.permissions =
            firstOrg.role === 'ORG_ADMIN'
              ? ['org.admin', 'campaign.manage', 'templates.manage', 'audience.manage', 'team.manage']
              : firstOrg.role === 'CAMPAIGN_MANAGER'
              ? ['campaign.manage', 'audience.manage', 'segments.manage', 'templates.read']
              : ['templates.manage', 'campaign.content.prepare'];
        } else {
          state.activeOrganization = null;
          state.permissions = ['portal.read', 'portal.subscribe', 'portal.feedback'];
        }
      })
      .addCase(loginThunk.rejected, (state, action) => {
        state.isLoading = false;
        state.isAuthenticated = false;
        state.error = action.payload?.detail || 'Login failed';
        state.fieldErrors = action.payload?.field_errors || null;
      });

    // Register
    builder
      .addCase(registerRecipientThunk.pending, (state) => {
        state.isLoading = true;
        state.error = null;
        state.fieldErrors = null;
      })
      .addCase(registerRecipientThunk.fulfilled, (state, action: PayloadAction<LoginResponse>) => {
        state.isLoading = false;
        state.isAuthenticated = true;
        state.actorType = 'recipient';
        state.user = action.payload.user;
        state.memberships = [];
        state.activeOrganization = null;
        state.permissions = ['portal.read', 'portal.subscribe', 'portal.feedback'];
      })
      .addCase(registerRecipientThunk.rejected, (state, action) => {
        state.isLoading = false;
        state.isAuthenticated = false;
        state.error = action.payload?.detail || 'Registration failed';
        state.fieldErrors = action.payload?.field_errors || null;
      });

    // Logout
    builder.addCase(logoutThunk.fulfilled, (state) => {
      state.isAuthenticated = false;
      state.actorType = null;
      state.user = null;
      state.activeOrganization = null;
      state.memberships = [];
      state.permissions = [];
      state.error = null;
      state.fieldErrors = null;
    });

    // Bootstrap Session
    builder
      .addCase(bootstrapSessionThunk.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(bootstrapSessionThunk.fulfilled, (state, action: PayloadAction<MeResponse>) => {
        state.isLoading = false;
        state.isInitialized = true;
        state.isAuthenticated = true;
        state.actorType = action.payload.actor_type;
        state.user = action.payload.user;
        state.activeOrganization = action.payload.active_organization || null;
        state.memberships = action.payload.memberships || [];
        state.permissions = action.payload.permissions || [];
      })
      .addCase(bootstrapSessionThunk.rejected, (state) => {
        state.isLoading = false;
        state.isInitialized = true;
        state.isAuthenticated = false;
        state.actorType = null;
        state.user = null;
        state.activeOrganization = null;
        state.memberships = [];
        state.permissions = [];
      });

    // Switch active organization
    builder
      .addCase(selectActiveOrgThunk.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(selectActiveOrgThunk.fulfilled, (state, action: PayloadAction<ActiveOrganizationContext>) => {
        state.isLoading = false;
        state.activeOrganization = action.payload;
        // Update permissions based on newly selected active org's role
        state.permissions =
          action.payload.role === 'ORG_ADMIN'
            ? ['org.admin', 'campaign.manage', 'templates.manage', 'audience.manage', 'team.manage']
            : action.payload.role === 'CAMPAIGN_MANAGER'
            ? ['campaign.manage', 'audience.manage', 'segments.manage', 'templates.read']
            : ['templates.manage', 'campaign.content.prepare'];
      })
      .addCase(selectActiveOrgThunk.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload?.detail || 'Failed to switch organization';
      });
  },
});

export const { clearAuthErrors, updateUser, forceLogout } = authSlice.actions;
export default authSlice.reducer;

