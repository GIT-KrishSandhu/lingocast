export type ActorType = 'staff' | 'recipient';

export type StaffRole = 'ORG_ADMIN' | 'CAMPAIGN_MANAGER' | 'COMMUNICATION_SPECIALIST';

export type MembershipStatus = 'ACTIVE' | 'INACTIVE' | 'SUSPENDED';

export interface OrganizationMembership {
  organization_id: string;
  organization_name: string;
  role: StaffRole;
  status: MembershipStatus;
}

export interface StaffUser {
  id: string;
  email: string;
  full_name: string;
  preferred_language?: string;
  is_active: boolean;
}

export interface RecipientUser {
  id: string;
  email: string;
  full_name: string;
  phone?: string;
  preferred_language: string;
  is_active: boolean;
}

export interface ActiveOrganizationContext {
  id: string;
  name: string;
  role: StaffRole;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  actor_type: ActorType;
  user: StaffUser | RecipientUser;
  memberships?: OrganizationMembership[];
}

export interface RegisterRecipientRequest {
  email: string;
  password: string;
  full_name: string;
  phone?: string;
  preferred_language?: string;
}

export interface TokenRefreshRequest {
  refresh: string;
}

export interface TokenRefreshResponse {
  access: string;
  refresh?: string;
}

export interface MeResponse {
  actor_type: ActorType;
  user: StaffUser | RecipientUser;
  active_organization?: ActiveOrganizationContext;
  memberships?: OrganizationMembership[];
  permissions: string[];
}

export interface OrganizationSummary {
  id: string;
  name: string;
  slug: string;
  status: string;
  role: StaffRole;
}

export interface SelectActiveOrgRequest {
  organization_id: string;
}

export interface SelectActiveOrgResponse {
  success: boolean;
  active_organization: ActiveOrganizationContext;
}

export interface StaffMemberDetail {
  id: string;
  membership_id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  role: StaffRole;
  status: MembershipStatus;
  created_at: string;
}

export interface ProvisionStaffRequest {
  email: string;
  full_name: string;
  role: StaffRole;
  password?: string;
}


