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
    '[DEV MOCK API ACTIVE] Using isolated in-memory mock adapter for development testing.'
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

    // GET /organizations/:id/staff/
    if (url.includes('/organizations/') && url.endsWith('/staff/') && method === 'get') {
      const mockStaffList = [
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
        {
          id: 'usr-specialist-03',
          membership_id: 'mem-spec-01',
          email: 'specialist@example.org',
          full_name: 'Priya Patel',
          is_active: true,
          role: 'COMMUNICATION_SPECIALIST',
          status: 'ACTIVE',
          created_at: '2026-01-17T09:15:00Z',
        },
      ];
      return Promise.reject({
        isMock: true,
        response: { status: 200, statusText: 'OK', headers: {}, config, data: mockStaffList } as AxiosResponse,
      });
    }

    // POST /organizations/:id/staff/
    if (url.includes('/organizations/') && url.endsWith('/staff/') && method === 'post') {
      const data = typeof config.data === 'string' ? JSON.parse(config.data) : config.data;
      const createdStaff = {
        id: `usr-${Date.now()}`,
        membership_id: `mem-${Date.now()}`,
        email: data?.email || 'newstaff@example.org',
        full_name: data?.full_name || 'New Staff',
        is_active: true,
        role: data?.role || 'CAMPAIGN_MANAGER',
        status: 'ACTIVE',
        created_at: new Date().toISOString(),
      };
      return Promise.reject({
        isMock: true,
        response: { status: 201, statusText: 'Created', headers: {}, config, data: createdStaff } as AxiosResponse,
      });
    }

    // PATCH /organizations/:id/staff/:membershipId/
    if (url.includes('/organizations/') && url.includes('/staff/') && method === 'patch') {
      const data = typeof config.data === 'string' ? JSON.parse(config.data) : config.data;
      const updatedStaff = {
        id: 'usr-manager-02',
        membership_id: 'mem-mgr-01',
        email: 'manager@example.org',
        full_name: 'Rajesh Sharma',
        is_active: true,
        role: data?.role || 'CAMPAIGN_MANAGER',
        status: data?.status || 'ACTIVE',
        created_at: '2026-01-16T11:30:00Z',
      };
      return Promise.reject({
        isMock: true,
        response: { status: 200, statusText: 'OK', headers: {}, config, data: updatedStaff } as AxiosResponse,
      });
    }

    // PATCH /me/
    if (url.endsWith('/me/') && method === 'patch') {
      const data = typeof config.data === 'string' ? JSON.parse(config.data) : config.data;
      const targetUser = { ...dynamicRecipients[0].user };
      if (data?.full_name) targetUser.full_name = data.full_name;
      if (data?.phone !== undefined) targetUser.phone = data.phone;
      if (data?.preferred_language) targetUser.preferred_language = data.preferred_language;

      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            actor_type: 'recipient',
            user: targetUser,
          },
        } as AxiosResponse,
      });
    }

    // AI Tasks Mock Endpoints
    if (url.includes('/ai-tasks/') && method === 'post') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 201,
          statusText: 'Created',
          headers: {},
          config,
          data: {
            id: 'mock-task-uuid-1234',
            status: 'QUEUED',
            task_type: 'CONTENT_GENERATION',
            campaign_id: 'camp-001',
            created_at: new Date().toISOString(),
          },
        } as AxiosResponse,
      });
    }

    if (url.includes('/ai-tasks/') && url.includes('/status') && method === 'get') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'mock-task-uuid-1234',
            status: 'COMPLETED',
            task_type: 'CONTENT_GENERATION',
            campaign_id: 'camp-001',
            campaign_content_id: 'mock-content-uuid-5678',
            result_metadata: { model: 'gemini-3.8-flash' },
            error_detail: '',
            retry_count: 0,
            started_at: new Date().toISOString(),
            completed_at: new Date().toISOString(),
          },
        } as AxiosResponse,
      });
    }

    // Portal communications mock
    if (url.includes('/portal/communications/') && method === 'get') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { count: 0, unread_count: 0, results: [] },
        } as AxiosResponse,
      });
    }

    // Content Review Mock
    if (url.includes('/contents/') && url.includes('/review') && method === 'post') {
      const data = typeof config.data === 'string' ? JSON.parse(config.data) : config.data;
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'mock-content-uuid-5678',
            language: 'en',
            subject: 'Review Updated',
            content: 'Approved body',
            content_status: 'GENERATED',
            approval_status: data?.action === 'approve' ? 'APPROVED' : data?.action === 'reject' ? 'REVISION_REQUIRED' : 'PENDING_REVIEW',
            review_feedback: data?.feedback || '',
          },
        } as AxiosResponse,
      });
    }

    // Content Evaluate Mock
    if (url.includes('/contents/') && url.includes('/evaluate') && method === 'post') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'mock-content-uuid-5678',
            quality_score: 95.0,
            compliance_status: 'PASSED',
            quality_metadata: {
              compliance_status: 'PASSED',
              overall_quality_score: 95.0,
              ai_recommendation: 'RECOMMEND_APPROVAL',
            },
          },
        } as AxiosResponse,
      });
    }

    // Content Sentiment Mock
    if (url.includes('/contents/') && url.includes('/sentiment') && method === 'post') {
      return Promise.reject({
        isMock: true,
        response: {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            sentiment: 'POSITIVE',
            sentiment_score: 0.7,
            detected_tone: 'informative',
            tone_alignment_score: 95.0,
            reading_ease_score: 75.0,
            reading_level: 'High School',
            urgency_level: 'LOW',
            tone_improvement_suggestions: ['Tone is clear and accessible.'],
          },
        } as AxiosResponse,
      });
    }

    return config;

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

