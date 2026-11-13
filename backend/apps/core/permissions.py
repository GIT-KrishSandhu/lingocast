from rest_framework import permissions
from apps.organizations.models import StaffRole

class IsStaffActor(permissions.BasePermission):
    message = 'Access restricted to authorized organization staff.'

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            getattr(request.user, 'actor_type', None) == 'staff'
        )

class IsRecipientActor(permissions.BasePermission):
    message = 'Access restricted to registered recipients.'

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            getattr(request.user, 'actor_type', None) == 'recipient'
        )

class HasActiveOrganization(permissions.BasePermission):
    message = 'An active organization membership is required to perform this action.'

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated and getattr(request.user, 'actor_type', None) == 'staff'):
            return False
        return bool(getattr(request, 'active_organization', None) and getattr(request, 'active_membership', None))

class IsOrganizationAdmin(permissions.BasePermission):
    message = 'Only Organization Administrators can perform this action.'

    def has_permission(self, request, view):
        if not HasActiveOrganization().has_permission(request, view):
            return False
        return request.active_membership.role == StaffRole.ORG_ADMIN

class IsCampaignManager(permissions.BasePermission):
    message = 'Only Campaign Managers and Organization Administrators can perform this action.'

    def has_permission(self, request, view):
        if not HasActiveOrganization().has_permission(request, view):
            return False
        return request.active_membership.role in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]

class IsCommunicationSpecialist(permissions.BasePermission):
    message = 'Only authorized staff (Communication Specialists, Campaign Managers, or Administrators) can perform this action.'

    def has_permission(self, request, view):
        if not HasActiveOrganization().has_permission(request, view):
            return False
        return request.active_membership.role in [
            StaffRole.ORG_ADMIN,
            StaffRole.CAMPAIGN_MANAGER,
            StaffRole.COMMUNICATION_SPECIALIST
        ]

