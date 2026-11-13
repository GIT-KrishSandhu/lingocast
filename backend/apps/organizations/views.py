from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from apps.organizations.models import Organization, OrganizationMembership, MembershipStatus, StaffRole
from apps.authentication.models import StaffUser
from apps.core.permissions import IsStaffActor, IsOrganizationAdmin
from apps.organizations.serializers import (
    OrganizationSerializer,
    SelectActiveOrgSerializer,
    StaffMemberDetailsSerializer,
    ProvisionStaffSerializer,
)

class MyOrganizationsView(APIView):
    permission_classes = [IsStaffActor]

    def get(self, request):
        memberships = OrganizationMembership.objects.select_related('organization').filter(
            staff_user=request.user,
            status=MembershipStatus.ACTIVE,
            organization__status='ACTIVE'
        )

        org_list = []
        for m in memberships:
            org_data = OrganizationSerializer(m.organization).data
            org_data['role'] = m.role
            org_list.append(org_data)

        return Response(org_list, status=status.HTTP_200_OK)

class SelectActiveOrganizationView(APIView):
    permission_classes = [IsStaffActor]

    def post(self, request):
        serializer = SelectActiveOrgSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        org_id = serializer.validated_data['organization_id']

        try:
            membership = OrganizationMembership.objects.select_related('organization').get(
                staff_user=request.user,
                organization_id=org_id,
                status=MembershipStatus.ACTIVE,
                organization__status='ACTIVE'
            )
        except OrganizationMembership.DoesNotExist:
            return Response(
                {'detail': 'You do not have an active membership in this organization.'},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response({
            'success': True,
            'active_organization': {
                'id': str(membership.organization.id),
                'name': membership.organization.name,
                'role': membership.role,
            }
        }, status=status.HTTP_200_OK)

class OrganizationStaffManagementView(APIView):
    permission_classes = [IsStaffActor, IsOrganizationAdmin]

    def get_organization(self, request, org_id):
        org = get_object_or_404(Organization, id=org_id)
        # Ensure user is Admin of THIS organization
        if str(request.active_organization.id) != str(org.id) or request.active_membership.role != StaffRole.ORG_ADMIN:
            self.permission_denied(request, message='You can only manage staff within your active administrative organization.')
        return org

    def get(self, request, org_id):
        org = self.get_organization(request, org_id)
        memberships = OrganizationMembership.objects.select_related('staff_user').filter(
            organization=org
        ).order_by('-created_at')

        serializer = StaffMemberDetailsSerializer(memberships, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, org_id):
        org = self.get_organization(request, org_id)
        serializer = ProvisionStaffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        full_name = serializer.validated_data['full_name']
        role = serializer.validated_data['role']
        password = serializer.validated_data.get('password', 'Password123!')

        staff_user, created = StaffUser.objects.get_or_create(
            email=email,
            defaults={'full_name': full_name, 'is_active': True}
        )
        if created:
            staff_user.set_password(password)
            staff_user.save()

        # Check existing membership
        membership, m_created = OrganizationMembership.objects.get_or_create(
            organization=org,
            staff_user=staff_user,
            defaults={'role': role, 'status': MembershipStatus.ACTIVE}
        )

        if not m_created:
            membership.role = role
            membership.status = MembershipStatus.ACTIVE
            membership.save()

        return Response(
            StaffMemberDetailsSerializer(membership).data,
            status=status.HTTP_201_CREATED if m_created else status.HTTP_200_OK
        )

class OrganizationStaffMembershipDetailView(APIView):
    permission_classes = [IsStaffActor, IsOrganizationAdmin]

    def patch(self, request, org_id, membership_id):
        if str(request.active_organization.id) != str(org_id):
            return Response({'detail': 'Cross-tenant modification forbidden.'}, status=status.HTTP_403_FORBIDDEN)

        membership = get_object_or_404(OrganizationMembership, id=membership_id, organization_id=org_id)

        role = request.data.get('role')
        new_status = request.data.get('status')

        if role and role in StaffRole.values:
            membership.role = role
        if new_status and new_status in MembershipStatus.values:
            membership.status = new_status

        membership.save()
        return Response(StaffMemberDetailsSerializer(membership).data, status=status.HTTP_200_OK)

