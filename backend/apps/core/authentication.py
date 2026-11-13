from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, AuthenticationFailed
from apps.authentication.models import StaffUser, Recipient
from apps.organizations.models import OrganizationMembership, MembershipStatus

class DualJWTAuthentication(JWTAuthentication):
    """
    Authenticates both StaffUser and Recipient tokens.
    Resolves active tenant context for staff via X-Organization-ID header.
    """
    def get_user(self, validated_token):
        user_id = validated_token.get('user_id')
        actor_type = validated_token.get('actor_type', 'staff')

        if not user_id:
            raise InvalidToken('Token contained no recognizable user identification')

        if actor_type == 'recipient':
            try:
                recipient = Recipient.objects.get(id=user_id)
            except Recipient.DoesNotExist:
                raise AuthenticationFailed('Recipient user not found', code='user_not_found')

            if not recipient.is_active:
                raise AuthenticationFailed('Recipient account is inactive', code='user_inactive')

            return recipient

        # Staff user authentication
        try:
            staff_user = StaffUser.objects.get(id=user_id)
        except StaffUser.DoesNotExist:
            raise AuthenticationFailed('Staff user not found', code='user_not_found')

        if not staff_user.is_active:
            raise AuthenticationFailed('Staff account is inactive', code='user_inactive')

        return staff_user

    def authenticate(self, request):
        auth_result = super().authenticate(request)
        if auth_result is None:
            return None

        user, token = auth_result

        if getattr(user, 'actor_type', None) == 'staff':
            org_id_header = request.headers.get('X-Organization-ID')
            active_membership = None

            if org_id_header:
                try:
                    active_membership = OrganizationMembership.objects.select_related('organization').get(
                        staff_user=user,
                        organization_id=org_id_header,
                        status=MembershipStatus.ACTIVE,
                        organization__status='ACTIVE'
                    )
                except (OrganizationMembership.DoesNotExist, ValueError):
                    active_membership = None

            if not active_membership:
                # Default to first active membership
                active_membership = OrganizationMembership.objects.select_related('organization').filter(
                    staff_user=user,
                    status=MembershipStatus.ACTIVE,
                    organization__status='ACTIVE'
                ).first()

            request.active_membership = active_membership
            request.active_organization = active_membership.organization if active_membership else None
        else:
            request.active_membership = None
            request.active_organization = None

        return (user, token)

