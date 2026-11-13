import { AxiosInstance, InternalAxiosRequestConfig, AxiosResponse } from 'axios';
import { MOCK_USERS, MOCK_ORGANIZATIONS } from './mockData';
import { LoginResponse, MeResponse, RegisterRecipientRequest, SelectActiveOrgResponse } from '@/types/auth';

/**
 * Isolated development-only mock adapter.
 * Explicitly logs warnings in console to avoid pretending to be a live backend.
 */
export function setupMockAdapter(axiosInstance: AxiosInstance) {
  // eslint-disable-next-line no-console
  console.warn(
    '[DEV MOCK API ACTIVE] Using isolated in-memory mock adapter for Milestone 1 frontend foundation development. Production endpoints are not live.'
  );

  let mockActiveOrgId = 'org-health-001';
  const dynamicRecipients = [...MOCK_USERS.recipients];

  axiosInstance.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
    const url = config.url || '';
    const method = (config.method || 'get').toLowerCase();

    // POST /auth/token/ (Login)
    if (url.endsWith('/auth/token/') && method === 'post') {
      const data = typeof config.data === 'string' ? JSON.parse(config.data) : config.data;
      const { email, password } = data || {};

      // 1. Check staff users
      const staffMatch = MOCK_USERS.staff.find(
        (s) => s.user.email.toLowerCase() === (email || '').toLowerCase()
      );
      if (staffMatch) {
        if (staffMatch.password !== password) {
          return Promise.reject({
            response: {
              status: 401,
              data: { detail: 'No active account found with the given credentials' },
            },
          });
        }

        const responseData: LoginResponse = {
          access: `mock-staff-jwt-access-${staffMatch.user.id}-${Date.now()}`,
          refresh: `mock-staff-jwt-refresh-${staffMatch.user.id}`,
          actor_type: 'staff',
          user: staffMatch.user,
          memberships: staffMatch.memberships,
        };

        mockActiveOrgId = staffMatch.memberships[0]?.organization_id || 'org-health-001';

        return Promise.reject({
          isMock: true,
          response: {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: responseData,
          } as AxiosResponse,
        });
      }

      // 2. Check recipients
      const recipientMatch = dynamicRecipients.find(
        (r) => r.user.email.toLowerCase() === (email || '').toLowerCase()
      );
      if (recipientMatch) {
        if (recipientMatch.password !== password) {
          return Promise.reject({
            response: {
              status: 401,
              data: { detail: 'No active account found with the given credentials' },
            },
          });
        }

        const responseData: LoginResponse = {
          access: `mock-rcp-jwt-access-${recipientMatch.user.id}-${Date.now()}`,
          refresh: `mock-rcp-jwt-refresh-${recipientMatch.user.id}`,
          actor_type: 'recipient',
          user: recipientMatch.user,
        };

        return Promise.reject({
          isMock: true,
          response: {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: responseData,
          } as AxiosResponse,
        });
      }

      // User not found
      return Promise.reject({
        response: {
          status: 401,
          data: { detail: 'No active account found with the given credentials' },
        },
      });
    }

    // POST /auth/register/ (Recipient registration)
    if (url.endsWith('/auth/register/') && method === 'post') {
      const data: RegisterRecipientRequest =
        typeof config.data === 'string' ? JSON.parse(config.data) : config.data;

      // Validation
      const existing = dynamicRecipients.some(
        (r) => r.user.email.toLowerCase() === data.email.toLowerCase()
      );
      if (existing) {
        return Promise.reject({
          response: {
            status: 400,
            data: {
              field_errors: { email: ['A recipient with this email already exists.'] },
              detail: 'Email already registered',
            },
          },
        });
      }

      const newRecipient = {
        user: {
          id: `rcp-gen-${Date.now()}`,
          email: data.email,
          full_name: data.full_name,
          phone: data.phone || '',
          preferred_language: data.preferred_language || 'English',
          is_active: true,
        },
        password: data.password,
      };
      dynamicRecipients.push(newRecipient);

      const responseData: LoginResponse = {
        access: `mock-rcp-jwt-access-${newRecipient.user.id}-${Date.now()}`,
        refresh: `mock-rcp-jwt-refresh-${newRecipient.user.id}`,
        actor_type: 'recipient',
        user: newRecipient.user,
      };

      return Promise.reject({
        isMock: true,
        response: {
          status: 201,
          statusText: 'Created',
          headers: {},
          config,
          data: responseData,
        } as AxiosResponse,
      });
    }

    // POST /auth/token/refresh/
    if (url.endsWith('/auth/token/refresh/') && method === 'post') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { access: `mock-refreshed-jwt-${Date.now()}` },
        } as AxiosResponse,
      });
    }

    // POST /auth/logout/
    if (url.endsWith('/auth/logout/') && method === 'post') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { detail: 'Logged out successfully' },
        } as AxiosResponse,
      });
    }

    // GET /me/
    if (url.endsWith('/me/') && method === 'get') {
      const authHeader = (config.headers?.Authorization as string) || '';
      if (!authHeader.startsWith('Bearer ')) {
        return Promise.reject({
          response: {
            status: 401,
            data: { detail: 'Authentication credentials were not provided.' },
          },
        });
      }

      // Check if recipient token
      if (authHeader.includes('mock-rcp-jwt-access')) {
        const found = dynamicRecipients[0];
        const res: MeResponse = {
          actor_type: 'recipient',
          user: found.user,
          permissions: ['portal.read', 'portal.subscribe', 'portal.feedback'],
        };
        return Promise.reject({
          isMock: true,
          response: { status: 200, statusText: 'OK', headers: {}, config, data: res } as AxiosResponse,
        });
      }

      // Check staff token
      let matchedStaff = MOCK_USERS.staff[0];
      if (authHeader.includes('usr-manager-02')) {
        matchedStaff = MOCK_USERS.staff[1];
      } else if (authHeader.includes('usr-specialist-03')) {
        matchedStaff = MOCK_USERS.staff[2];
      }

      const activeOrg = matchedStaff.memberships.find((m) => m.organization_id === mockActiveOrgId) ||
        matchedStaff.memberships[0];

      const res: MeResponse = {
        actor_type: 'staff',
        user: matchedStaff.user,
        memberships: matchedStaff.memberships,
        active_organization: {
          id: activeOrg.organization_id,
          name: activeOrg.organization_name,
          role: activeOrg.role,
        },
        permissions:
          activeOrg.role === 'ORG_ADMIN'
            ? ['org.admin', 'campaign.manage', 'templates.manage', 'audience.manage', 'team.manage']
            : activeOrg.role === 'CAMPAIGN_MANAGER'
            ? ['campaign.manage', 'audience.manage', 'segments.manage', 'templates.read']
            : ['templates.manage', 'campaign.content.prepare'],
      };

      return Promise.reject({
        isMock: true,
        response: { status: 200, statusText: 'OK', headers: {}, config, data: res } as AxiosResponse,
      });
    }

    // GET /organizations/mine/
    if (url.endsWith('/organizations/mine/') && method === 'get') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: MOCK_ORGANIZATIONS,
        } as AxiosResponse,
      });
    }

    // POST /organizations/active/
    if (url.endsWith('/organizations/active/') && method === 'post') {
      const data = typeof config.data === 'string' ? JSON.parse(config.data) : config.data;
      const orgId = data?.organization_id;

      // Find org
      const found = MOCK_ORGANIZATIONS.find((o) => o.id === orgId);
      if (!found) {
        return Promise.reject({
          response: {
            status: 403,
            data: { detail: 'You do not have an active membership in this organization.' },
          },
        });
      }

      mockActiveOrgId = orgId;
      const res: SelectActiveOrgResponse = {
        success: true,
        active_organization: {
          id: found.id,
          name: found.name,
          role: found.role,
        },
      };

      return Promise.reject({
        isMock: true,
        response: { status: 200, statusText: 'OK', headers: {}, config, data: res } as AxiosResponse,
      });
    }

    return config;
  });

  // Interceptor to unwrap successful mock rejections
  axiosInstance.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error && error.isMock && error.response) {
        return Promise.resolve(error.response);
      }
      return Promise.reject(error);
    }
  );
}

