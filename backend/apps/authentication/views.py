from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from apps.authentication.models import StaffUser, Recipient
from apps.organizations.models import OrganizationMembership, MembershipStatus, StaffRole
from apps.authentication.serializers import (
    LoginRequestSerializer,
    RecipientRegistrationSerializer,
    StaffUserSerializer,
    RecipientSerializer,
    OrganizationMembershipSummarySerializer,
    ProfileUpdateSerializer,
)

def generate_tokens_for_user(user, actor_type):
    refresh = RefreshToken.for_user(user)
    refresh['actor_type'] = actor_type
    refresh['user_id'] = str(user.id)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email'].lower().strip()
        password = serializer.validated_data['password']

        # 1. Try StaffUser first
        try:
            staff_user = StaffUser.objects.get(email=email)
            if staff_user.check_password(password):
                if not staff_user.is_active:
                    return Response(
                        {'detail': 'Staff account is inactive.'},
                        status=status.HTTP_401_UNAUTHORIZED
                    )

                tokens = generate_tokens_for_user(staff_user, 'staff')
                memberships = OrganizationMembership.objects.select_related('organization').filter(
                    staff_user=staff_user,
                    status=MembershipStatus.ACTIVE,
                    organization__status='ACTIVE'
                )

                return Response({
                    'access': tokens['access'],
                    'refresh': tokens['refresh'],
                    'actor_type': 'staff',
                    'user': StaffUserSerializer(staff_user).data,
                    'memberships': OrganizationMembershipSummarySerializer(memberships, many=True).data,
                }, status=status.HTTP_200_OK)
        except StaffUser.DoesNotExist:
            pass

        # 2. Try Recipient
        try:
            recipient = Recipient.objects.get(email=email)
            if recipient.check_password(password):
                if not recipient.is_active:
                    return Response(
                        {'detail': 'Recipient account is inactive.'},
                        status=status.HTTP_401_UNAUTHORIZED
                    )

                tokens = generate_tokens_for_user(recipient, 'recipient')
                return Response({
                    'access': tokens['access'],
                    'refresh': tokens['refresh'],
                    'actor_type': 'recipient',
                    'user': RecipientSerializer(recipient).data,
                }, status=status.HTTP_200_OK)
        except Recipient.DoesNotExist:
            pass

        return Response(
            {'detail': 'No active account found with the given credentials.'},
            status=status.HTTP_401_UNAUTHORIZED
        )

class RecipientRegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RecipientRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        recipient = serializer.save()

        tokens = generate_tokens_for_user(recipient, 'recipient')
        return Response({
            'access': tokens['access'],
            'refresh': tokens['refresh'],
            'actor_type': 'recipient',
            'user': RecipientSerializer(recipient).data,
        }, status=status.HTTP_201_CREATED)

class LogoutView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        return Response({'detail': 'Logged out successfully.'}, status=status.HTTP_200_OK)

class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        actor_type = getattr(user, 'actor_type', 'staff')

        if actor_type == 'recipient':
            return Response({
                'actor_type': 'recipient',
                'user': RecipientSerializer(user).data,
                'permissions': ['portal.read', 'portal.subscribe', 'portal.feedback'],
            })

        # Staff user
        memberships = OrganizationMembership.objects.select_related('organization').filter(
            staff_user=user,
            status=MembershipStatus.ACTIVE,
            organization__status='ACTIVE'
        )

        active_org = getattr(request, 'active_organization', None)
        active_membership = getattr(request, 'active_membership', None)

        permissions_list = []
        if active_membership:
            if active_membership.role == StaffRole.ORG_ADMIN:
                permissions_list = [
                    'org.admin',
                    'team.manage',
                    'audience.manage',
                    'segments.manage',
                    'campaign.manage',
                    'templates.manage',
                    'templates.read',
                    'campaign.content.prepare',
                ]
            elif active_membership.role == StaffRole.CAMPAIGN_MANAGER:
                permissions_list = [
                    'audience.manage',
                    'segments.manage',
                    'campaign.manage',
                    'templates.read',
                    'campaign.content.prepare',
                ]
            elif active_membership.role == StaffRole.COMMUNICATION_SPECIALIST:
                permissions_list = [
                    'templates.manage',
                    'templates.read',
                    'campaign.content.prepare',
                ]

        active_org_data = None
        if active_org and active_membership:
            active_org_data = {
                'id': str(active_org.id),
                'name': active_org.name,
                'role': active_membership.role,
            }

        return Response({
            'actor_type': 'staff',
            'user': StaffUserSerializer(user).data,
            'active_organization': active_org_data,
            'memberships': OrganizationMembershipSummarySerializer(memberships, many=True).data,
            'permissions': permissions_list,
        })

    def patch(self, request):
        serializer = ProfileUpdateSerializer(instance=request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        actor_type = getattr(request.user, 'actor_type', 'staff')
        user_data = (
            RecipientSerializer(request.user).data
            if actor_type == 'recipient'
            else StaffUserSerializer(request.user).data
        )
        return Response({
            'actor_type': actor_type,
            'user': user_data,
        })


class MultiActorTokenRefreshView(APIView):
    """
    Refresh endpoint supporting both StaffUser and Recipient tokens without
    querying AUTH_USER_MODEL (StaffUser) for recipient refresh tokens.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_refresh = request.data.get('refresh')
        if not raw_refresh:
            return Response(
                {'refresh': ['This field is required.']},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            token = RefreshToken(raw_refresh)
        except TokenError:
            return Response(
                {'detail': 'Token is invalid or expired', 'code': 'token_not_valid'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        actor_type = token.get('actor_type', 'staff')
        user_id = token.get('user_id')
        if not user_id:
            return Response(
                {'detail': 'Token contained no recognizable user identification', 'code': 'token_not_valid'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        model_cls = Recipient if actor_type == 'recipient' else StaffUser
        try:
            user = model_cls.objects.get(id=user_id, is_active=True)
        except model_cls.DoesNotExist:
            return Response(
                {'detail': 'User not found or inactive.', 'code': 'token_not_valid'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        rotated = generate_tokens_for_user(user, actor_type)
        return Response({
            'access': rotated['access'],
            'refresh': rotated['refresh'],
        }, status=status.HTTP_200_OK)


