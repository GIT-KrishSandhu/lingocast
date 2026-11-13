import { describe, it, expect } from 'vitest';
import { canAccessRoute, hasPermission, ROLE_PERMISSIONS } from '../permissions';

describe('Permissions and Route Access', () => {
  it('correctly maps roles to permissions', () => {
    expect(ROLE_PERMISSIONS.ORG_ADMIN).toContain('org.admin');
    expect(ROLE_PERMISSIONS.ORG_ADMIN).toContain('team.manage');

    expect(ROLE_PERMISSIONS.CAMPAIGN_MANAGER).not.toContain('org.admin');
    expect(ROLE_PERMISSIONS.CAMPAIGN_MANAGER).not.toContain('team.manage');
    expect(ROLE_PERMISSIONS.CAMPAIGN_MANAGER).toContain('campaign.manage');

    expect(ROLE_PERMISSIONS.COMMUNICATION_SPECIALIST).not.toContain('campaign.manage');
    expect(ROLE_PERMISSIONS.COMMUNICATION_SPECIALIST).toContain('templates.manage');
  });

  it('checks permissions using hasPermission helper', () => {
    const userPerms = ['campaign.manage', 'templates.read'];
    expect(hasPermission(userPerms, 'campaign.manage')).toBe(true);
    expect(hasPermission(userPerms, 'org.admin')).toBe(false);
  });

  it('controls route access based on actor type and role', () => {
    // Unauthenticated
    expect(canAccessRoute(null, null, '/app/dashboard')).toBe(false);
    expect(canAccessRoute(null, null, '/portal')).toBe(false);

    // Recipient trying to access staff routes
    expect(canAccessRoute('recipient', null, '/app/dashboard')).toBe(false);
    expect(canAccessRoute('recipient', null, '/app/campaigns')).toBe(false);

    // Recipient accessing portal routes
    expect(canAccessRoute('recipient', null, '/portal')).toBe(true);
    expect(canAccessRoute('recipient', null, '/portal/channels')).toBe(true);

    // Staff trying to access recipient portal
    expect(canAccessRoute('staff', 'ORG_ADMIN', '/portal')).toBe(false);

    // Organization Administrator accessing team management
    expect(canAccessRoute('staff', 'ORG_ADMIN', '/app/team')).toBe(true);

    // Campaign Manager denied access to team management
    expect(canAccessRoute('staff', 'CAMPAIGN_MANAGER', '/app/team')).toBe(false);

    // Campaign Manager allowed access to campaigns & audience
    expect(canAccessRoute('staff', 'CAMPAIGN_MANAGER', '/app/campaigns')).toBe(true);
    expect(canAccessRoute('staff', 'CAMPAIGN_MANAGER', '/app/audience')).toBe(true);

    // Communication Specialist denied access to audience & campaigns
    expect(canAccessRoute('staff', 'COMMUNICATION_SPECIALIST', '/app/audience')).toBe(false);
    expect(canAccessRoute('staff', 'COMMUNICATION_SPECIALIST', '/app/team')).toBe(false);
    expect(canAccessRoute('staff', 'COMMUNICATION_SPECIALIST', '/app/templates')).toBe(true);
  });
});

