import { StaffUser, RecipientUser, OrganizationMembership, OrganizationSummary } from '@/types/auth';

export const MOCK_ORGANIZATIONS: OrganizationSummary[] = [
  {
    id: 'org-health-001',
    name: 'State Health Department',
    slug: 'state-health-dept',
    status: 'ACTIVE',
    role: 'ORG_ADMIN',
  },
  {
    id: 'org-edu-002',
    name: 'State Education Council',
    slug: 'state-edu-council',
    status: 'ACTIVE',
    role: 'ORG_ADMIN',
  },
];

export const MOCK_USERS: {
  staff: Array<{
    user: StaffUser;
    password: string;
    memberships: OrganizationMembership[];
  }>;
  recipients: Array<{
    user: RecipientUser;
    password: string;
  }>;
} = {
  staff: [
    {
      user: {
        id: 'usr-admin-01',
        email: 'admin@example.org',
        full_name: 'Dr. Anita Roy (Admin)',
        is_active: true,
      },
      password: 'Password123!',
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
    },
    {
      user: {
        id: 'usr-manager-02',
        email: 'manager@example.org',
        full_name: 'Rajesh Sharma (Campaign Manager)',
        is_active: true,
      },
      password: 'Password123!',
      memberships: [
        {
          organization_id: 'org-health-001',
          organization_name: 'State Health Department',
          role: 'CAMPAIGN_MANAGER',
          status: 'ACTIVE',
        },
      ],
    },
    {
      user: {
        id: 'usr-specialist-03',
        email: 'specialist@example.org',
        full_name: 'Priya Patel (Communication Specialist)',
        is_active: true,
      },
      password: 'Password123!',
      memberships: [
        {
          organization_id: 'org-health-001',
          organization_name: 'State Health Department',
          role: 'COMMUNICATION_SPECIALIST',
          status: 'ACTIVE',
        },
      ],
    },
  ],
  recipients: [
    {
      user: {
        id: 'rcp-citizen-01',
        email: 'citizen@example.org',
        full_name: 'Vikram Seth',
        phone: '+919876543210',
        preferred_language: 'Hindi',
        is_active: true,
      },
      password: 'Password123!',
    },
  ],
};

