import { StaffRole, ActorType } from '@/types/auth';

export type AppPermission =
  | 'org.admin'
  | 'team.manage'
  | 'audience.manage'
  | 'segments.manage'
  | 'campaign.manage'
  | 'templates.manage'
  | 'templates.read'
  | 'campaign.content.prepare'
  | 'portal.read'
  | 'portal.subscribe'
  | 'portal.feedback';

export const ROLE_PERMISSIONS: Record<StaffRole, AppPermission[]> = {
  ORG_ADMIN: [
    'org.admin',
    'team.manage',
    'audience.manage',
    'segments.manage',
    'campaign.manage',
    'templates.manage',
    'templates.read',
    'campaign.content.prepare',
  ],
  CAMPAIGN_MANAGER: [
    'audience.manage',
    'segments.manage',
    'campaign.manage',
    'templates.read',
    'campaign.content.prepare',
  ],
  COMMUNICATION_SPECIALIST: [
    'templates.manage',
    'templates.read',
    'campaign.content.prepare',
  ],
};

export const RECIPIENT_PERMISSIONS: AppPermission[] = [
  'portal.read',
  'portal.subscribe',
  'portal.feedback',
];

export const hasPermission = (
  userPermissions: string[],
  requiredPermission: AppPermission
): boolean => {
  return userPermissions.includes(requiredPermission);
};

export const canAccessRoute = (
  actorType: ActorType | null,
  role: StaffRole | null,
  pathname: string
): boolean => {
  if (!actorType) return false;

  // Recipient routes
  if (pathname.startsWith('/portal')) {
    return actorType === 'recipient';
  }

  // Staff routes
  if (pathname.startsWith('/app')) {
    if (actorType !== 'staff' || !role) return false;

    if (pathname.startsWith('/app/team')) {
      return role === 'ORG_ADMIN';
    }

    if (pathname.startsWith('/app/audience') || pathname.startsWith('/app/segments')) {
      return role === 'ORG_ADMIN' || role === 'CAMPAIGN_MANAGER';
    }

    if (pathname.startsWith('/app/campaigns')) {
      return role === 'ORG_ADMIN' || role === 'CAMPAIGN_MANAGER';
    }

    if (pathname.startsWith('/app/templates')) {
      return true; // Admin and Specialist manage, Manager can read/use
    }

    if (pathname === '/app' || pathname === '/app/dashboard') {
      return true;
    }

    return true;
  }

  return false;
};

