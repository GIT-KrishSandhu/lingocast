from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from apps.core.permissions import IsStaffActor, IsCommunicationSpecialist
from apps.campaigns.models import (
    Campaign,
    CampaignSegment,
    CampaignAssignment,
    CampaignTemplate,
    CampaignContent,
    CampaignStatus,
)
from apps.campaigns.serializers import (
    CampaignSerializer,
    RejectCampaignSerializer,
    CampaignAssignmentSerializer,
    CampaignAssignmentDetailSerializer,
    CampaignContentSerializer,
    SelectTemplateSerializer,
)
from apps.organizations.models import OrganizationMembership, StaffRole, MembershipStatus


class CampaignViewSet(viewsets.ModelViewSet):
    serializer_class = CampaignSerializer
    permission_classes = [IsStaffActor, IsCommunicationSpecialist]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'campaign_type']
    search_fields = ['title', 'description', 'objectives']
    ordering_fields = ['created_at', 'starts_at', 'title', 'status']
    ordering = ['-created_at']

    def get_queryset(self):
        active_org = getattr(self.request, 'active_organization', None)
        membership = getattr(self.request, 'active_membership', None)

        if not active_org or not membership:
            return Campaign.objects.none()

        qs = Campaign.objects.filter(organization=active_org).prefetch_related(
            'segments',
            'assigned_memberships',
            'assigned_memberships__staff_user'
        ).select_related(
            'created_by_membership__staff_user',
            'approved_by_membership__staff_user'
        )

        # Communication Specialists only see campaigns explicitly assigned to them
        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            qs = qs.filter(assigned_memberships=membership)

        return qs

    def perform_create(self, serializer):
        membership = getattr(self.request, 'active_membership', None)
        if not membership or membership.role not in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]:
            raise PermissionDenied("Only Organization Administrators and Campaign Managers can create campaigns.")
        serializer.save()

    def perform_update(self, serializer):
        membership = getattr(self.request, 'active_membership', None)
        if not membership or membership.role not in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]:
            raise PermissionDenied("Only Organization Administrators and Campaign Managers can edit campaigns.")
        serializer.save()

    def perform_destroy(self, instance):
        membership = getattr(self.request, 'active_membership', None)
        if not membership or membership.role not in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]:
            raise PermissionDenied("Only Organization Administrators and Campaign Managers can delete campaigns.")
        if instance.status != CampaignStatus.DRAFT:
            raise ValidationError(
                f"Only DRAFT campaigns can be deleted. Current campaign is in '{instance.status}' status."
            )
        instance.delete()

    @action(detail=True, methods=['post'], url_path='submit')
    def submit_for_review(self, request, pk=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if not membership or membership.role not in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]:
            raise PermissionDenied("Only Organization Administrators and Campaign Managers can submit campaigns for review.")

        if campaign.status not in [CampaignStatus.DRAFT, CampaignStatus.REJECTED]:
            return Response(
                {"detail": f"Campaign cannot be submitted from status '{campaign.status}'. Only DRAFT or REJECTED campaigns can be submitted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        campaign.status = CampaignStatus.IN_REVIEW
        campaign.rejection_reason = ''
        campaign.save(update_fields=['status', 'rejection_reason', 'updated_at'])

        return Response(self.get_serializer(campaign).data)

    @action(detail=True, methods=['post'], url_path='approve')
    def approve_campaign(self, request, pk=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if not membership or membership.role != StaffRole.ORG_ADMIN:
            raise PermissionDenied("Only Organization Administrators can approve campaigns.")

        if campaign.status != CampaignStatus.IN_REVIEW:
            return Response(
                {"detail": f"Campaign cannot be approved from status '{campaign.status}'. Only campaigns IN_REVIEW can be approved."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Creator self-approval restriction: if creator is current user and another admin exists
        if campaign.created_by_membership_id == membership.id:
            other_admins = OrganizationMembership.objects.filter(
                organization=campaign.organization,
                role=StaffRole.ORG_ADMIN,
                status=MembershipStatus.ACTIVE
            ).exclude(id=membership.id).exists()
            if other_admins:
                return Response(
                    {"detail": "A campaign creator cannot self-approve their own campaign when another Organization Administrator is available."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        campaign.status = CampaignStatus.APPROVED
        campaign.approved_by_membership = membership
        campaign.reviewed_at = timezone.now()
        campaign.rejection_reason = ''
        campaign.save(update_fields=['status', 'approved_by_membership', 'reviewed_at', 'rejection_reason', 'updated_at'])

        return Response(self.get_serializer(campaign).data)

    @action(detail=True, methods=['post'], url_path='reject')
    def reject_campaign(self, request, pk=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if not membership or membership.role != StaffRole.ORG_ADMIN:
            raise PermissionDenied("Only Organization Administrators can reject campaigns.")

        if campaign.status != CampaignStatus.IN_REVIEW:
            return Response(
                {"detail": f"Campaign cannot be rejected from status '{campaign.status}'. Only campaigns IN_REVIEW can be rejected."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = RejectCampaignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        campaign.status = CampaignStatus.REJECTED
        campaign.approved_by_membership = membership
        campaign.reviewed_at = timezone.now()
        campaign.rejection_reason = serializer.validated_data['reason']
        campaign.save(update_fields=['status', 'approved_by_membership', 'reviewed_at', 'rejection_reason', 'updated_at'])

        return Response(self.get_serializer(campaign).data)

    @action(detail=True, methods=['post'], url_path='assignments')
    def assign_staff(self, request, pk=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if not membership or membership.role not in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]:
            raise PermissionDenied("Only Organization Administrators and Campaign Managers can assign staff to campaigns.")

        serializer = CampaignAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        target_membership_id = serializer.validated_data['membership_id']
        try:
            target_membership = OrganizationMembership.objects.get(
                id=target_membership_id,
                organization=campaign.organization,
                status=MembershipStatus.ACTIVE
            )
        except OrganizationMembership.DoesNotExist:
            return Response(
                {"detail": "Staff membership does not exist in the active organization."},
                status=status.HTTP_404_NOT_FOUND
            )

        assignment, created = CampaignAssignment.objects.get_or_create(
            campaign=campaign,
            membership=target_membership
        )

        return Response(
            CampaignAssignmentDetailSerializer(target_membership).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    @action(detail=True, methods=['delete'], url_path=r'assignments/(?P<membership_id>[^/.]+)')
    def unassign_staff(self, request, pk=None, membership_id=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if not membership or membership.role not in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]:
            raise PermissionDenied("Only Organization Administrators and Campaign Managers can remove staff assignments.")

        deleted_count, _ = CampaignAssignment.objects.filter(
            campaign=campaign,
            membership_id=membership_id
        ).delete()

        if deleted_count == 0:
            return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get', 'post'], url_path='contents')
    def campaign_contents(self, request, pk=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            if not campaign.assigned_memberships.filter(id=membership.id).exists():
                raise PermissionDenied("Communication Specialists can only view or prepare content for campaigns assigned to them.")

        if request.method == 'GET':
            contents = campaign.contents.all()
            return Response(CampaignContentSerializer(contents, many=True).data)

        serializer = CampaignContentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        content = serializer.save(campaign=campaign)
        return Response(CampaignContentSerializer(content).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['patch', 'delete'], url_path=r'contents/(?P<content_id>[^/.]+)')
    def campaign_content_detail(self, request, pk=None, content_id=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            if not campaign.assigned_memberships.filter(id=membership.id).exists():
                raise PermissionDenied("Communication Specialists can only view or prepare content for campaigns assigned to them.")

        try:
            content = campaign.contents.get(id=content_id)
        except CampaignContent.DoesNotExist:
            return Response({"detail": "Campaign content not found."}, status=status.HTTP_404_NOT_FOUND)

        if request.method == 'DELETE':
            content.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = CampaignContentSerializer(content, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='select-template')
    def select_template(self, request, pk=None):
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            if not campaign.assigned_memberships.filter(id=membership.id).exists():
                raise PermissionDenied("Communication Specialists can only select templates for campaigns assigned to them.")

        serializer = SelectTemplateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        template_id = serializer.validated_data['template_id']
        from apps.templates.models import CommunicationTemplate
        try:
            template = CommunicationTemplate.objects.get(
                id=template_id,
                organization=campaign.organization,
                is_active=True
            )
        except CommunicationTemplate.DoesNotExist:
            return Response(
                {"detail": "Template not found or does not belong to the active organization."},
                status=status.HTTP_404_NOT_FOUND
            )

        # 1. Record selection in CampaignTemplate
        campaign_template, _ = CampaignTemplate.objects.get_or_create(
            campaign=campaign,
            template=template
        )

        # 2. Copy template content into a new independent CampaignContent record
        # Notice: CampaignContent has NO template_id foreign key!
        content = CampaignContent.objects.create(
            campaign=campaign,
            language=template.language,
            subject=template.subject,
            content=template.body_template,
            content_status='DRAFT'
        )

        return Response({
            "message": "Template selected and content copied independently to campaign.",
            "campaign_template_id": str(campaign_template.id),
            "content": CampaignContentSerializer(content).data,
        }, status=status.HTTP_201_CREATED)

