from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from apps.core.permissions import IsStaffActor, IsCommunicationSpecialist
from apps.core.languages import normalize_language_code, get_language_display_name
from apps.campaigns.models import (
    Campaign,
    CampaignSegment,
    CampaignAssignment,
    CampaignTemplate,
    CampaignContent,
    CampaignDeliveryRecord,
    ContentApprovalStatus,
    CampaignStatus,
)
from apps.campaigns.serializers import (
    CampaignSerializer,
    RejectCampaignSerializer,
    CampaignAssignmentSerializer,
    CampaignAssignmentDetailSerializer,
    CampaignContentSerializer,
    CampaignDeliveryRecordSerializer,
    SelectTemplateSerializer,
)
from apps.organizations.models import OrganizationMembership, StaffRole, MembershipStatus
from apps.organizations.serializers import StaffMemberDetailsSerializer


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

    @action(detail=False, methods=['get'], url_path='assignable-staff')
    def assignable_staff(self, request):
        """Return active staff memberships in the active organization for assignment by Admins or Managers."""
        membership = getattr(request, 'active_membership', None)
        organization = getattr(request, 'active_organization', None)

        if not organization or not membership or membership.role not in [StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER]:
            raise PermissionDenied("Only Organization Administrators and Campaign Managers can view assignable staff.")

        memberships = OrganizationMembership.objects.select_related('staff_user').filter(
            organization=organization,
            status=MembershipStatus.ACTIVE,
        ).order_by('-created_at')

        return Response(StaffMemberDetailsSerializer(memberships, many=True).data, status=status.HTTP_200_OK)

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

        if 'content' in request.data and not str(request.data.get('content') or '').strip():
            return Response({"detail": "Content body cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = CampaignContentSerializer(content, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path=r'contents/(?P<content_id>[^/.]+)/review')
    def review_campaign_content(self, request, pk=None, content_id=None):
        """Human review & approval workflow for campaign content variants."""
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        try:
            content = campaign.contents.get(id=content_id)
        except CampaignContent.DoesNotExist:
            return Response({"detail": "Campaign content not found."}, status=status.HTTP_404_NOT_FOUND)

        action_type = request.data.get('action') # 'submit', 'approve', 'reject'
        feedback = request.data.get('feedback', '')

        if action_type == 'submit':
            # Specialists and Managers can submit content for review
            if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
                if not campaign.assigned_memberships.filter(id=membership.id).exists():
                    raise PermissionDenied("Specialists can only submit content for assigned campaigns.")
            content.approval_status = 'PENDING_REVIEW'
            content.review_feedback = feedback
            content.save(update_fields=['approval_status', 'review_feedback', 'updated_at'])
            return Response(CampaignContentSerializer(content).data)

        elif action_type in ('approve', 'reject'):
            # Only Org Admin or Campaign Manager can approve/reject
            if membership.role not in (StaffRole.ORG_ADMIN, StaffRole.CAMPAIGN_MANAGER):
                raise PermissionDenied("Only Organization Administrators and Campaign Managers can approve or reject content.")

            if action_type == 'approve':
                content.approval_status = 'APPROVED'
                content.approved_by_membership = membership
                content.reviewed_at = timezone.now()
                content.review_feedback = feedback
            else:
                content.approval_status = 'REVISION_REQUIRED'
                content.approved_by_membership = None
                content.reviewed_at = timezone.now()
                content.review_feedback = feedback or "Revisions requested by reviewer."

            content.save(update_fields=['approval_status', 'approved_by_membership', 'reviewed_at', 'review_feedback', 'updated_at'])
            return Response(CampaignContentSerializer(content).data)

        return Response(
            {"detail": "Invalid review action. Allowed actions: 'submit', 'approve', 'reject'."},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=True, methods=['post'], url_path=r'contents/(?P<content_id>[^/.]+)/evaluate')
    def evaluate_campaign_content(self, request, pk=None, content_id=None):
        """Execute automated quality and compliance inspection on a content variant."""
        campaign = self.get_object()
        try:
            content = campaign.contents.get(id=content_id)
        except CampaignContent.DoesNotExist:
            return Response({"detail": "Campaign content not found."}, status=status.HTTP_404_NOT_FOUND)

        from apps.ai.services import AIServiceClient
        client = AIServiceClient()
        try:
            res = client.validate_compliance({
                'text': content.content,
                'subject': content.subject,
                'campaign_type': campaign.campaign_type,
                'language': normalize_language_code(content.language) or 'en',
                'channel_type': request.data.get('channel_type', 'EMAIL')
            })
            content.quality_score = res.get('overall_quality_score')
            content.compliance_status = res.get('compliance_status', 'NOT_EVALUATED')
            content.quality_metadata = res
            content.save(update_fields=['quality_score', 'compliance_status', 'quality_metadata', 'updated_at'])
            return Response(CampaignContentSerializer(content).data)
        except Exception as exc:
            return Response({"detail": f"Evaluation failed: {str(exc)}"}, status=status.HTTP_502_BAD_GATEWAY)

    @action(detail=True, methods=['post'], url_path=r'contents/(?P<content_id>[^/.]+)/sentiment')
    def analyze_content_sentiment(self, request, pk=None, content_id=None):
        """Execute sentiment, tone, and reading ease analysis on a content variant."""
        campaign = self.get_object()
        try:
            content = campaign.contents.get(id=content_id)
        except CampaignContent.DoesNotExist:
            return Response({"detail": "Campaign content not found."}, status=status.HTTP_404_NOT_FOUND)

        from apps.ai.services import AIServiceClient
        client = AIServiceClient()
        try:
            res = client.analyze_sentiment({
                'text': content.content,
                'subject': content.subject,
                'language': normalize_language_code(content.language) or 'en',
                'target_tone': request.data.get('target_tone', 'informative')
            })
            return Response(res)
        except Exception as exc:
            return Response({"detail": f"Sentiment analysis failed: {str(exc)}"}, status=status.HTTP_502_BAD_GATEWAY)

    @action(detail=True, methods=['get'], url_path='eligible-demo-recipients')
    def eligible_demo_recipients(self, request, pk=None):
        """List eligible linked AudienceRecord / Recipient targets within the active organization."""
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)
        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            if not campaign.assigned_memberships.filter(id=membership.id).exists():
                raise PermissionDenied("Communication Specialists can only view targets for assigned campaigns.")

        from apps.audience.models import AudienceRecord
        records = AudienceRecord.objects.filter(
            organization=campaign.organization,
            is_active=True,
            recipient__isnull=False,
            recipient__is_active=True,
        ).select_related('recipient').order_by('full_name')

        results = [
            {
                'audience_record_id': str(r.id),
                'recipient_id': str(r.recipient.id),
                'full_name': r.recipient.full_name,
                'email': r.recipient.email,
                'preferred_language': normalize_language_code(r.recipient.preferred_language) or 'en',
                'preferred_language_name': get_language_display_name(r.recipient.preferred_language),
                'city': r.city,
                'state': r.state,
            }
            for r in records
        ]
        return Response({'count': len(results), 'results': results})

    @action(detail=True, methods=['get'], url_path='demo-deliveries')
    def list_demo_deliveries(self, request, pk=None):
        """List local/demo in-app delivery records for this campaign."""
        campaign = self.get_object()
        deliveries = campaign.delivery_records.select_related(
            'recipient', 'audience_record', 'sent_by_membership__staff_user'
        ).all()
        return Response(CampaignDeliveryRecordSerializer(deliveries, many=True).data)

    @action(detail=True, methods=['post'], url_path=r'contents/(?P<content_id>[^/.]+)/send-demo')
    def send_demo_alert(self, request, pk=None, content_id=None):
        """
        Local/Demo In-App Delivery workflow (M1/M2 verification journey D).
        Persists CampaignDeliveryRecord entries for selected eligible recipients
        using only APPROVED campaign content and resolving matching approved translations.
        """
        campaign = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            if not campaign.assigned_memberships.filter(id=membership.id).exists():
                raise PermissionDenied("Communication Specialists can only dispatch demo alerts for assigned campaigns.")

        try:
            selected_content = campaign.contents.get(id=content_id)
        except CampaignContent.DoesNotExist:
            return Response({"detail": "Campaign content not found."}, status=status.HTTP_404_NOT_FOUND)

        if selected_content.approval_status != ContentApprovalStatus.APPROVED:
            return Response(
                {"detail": "Only APPROVED campaign content may be sent to recipients. Please complete content review first."},
                status=status.HTTP_400_BAD_REQUEST
            )

        audience_ids = request.data.get('audience_record_ids') or []
        recipient_ids = request.data.get('recipient_ids') or []
        if not audience_ids and not recipient_ids:
            return Response(
                {"detail": "Please select at least one eligible recipient or audience target."},
                status=status.HTTP_400_BAD_REQUEST
            )

        from apps.audience.models import AudienceRecord
        from apps.authentication.models import Recipient

        targets = []  # tuples of (audience_record_or_None, recipient_or_None)
        if audience_ids:
            aud_qs = AudienceRecord.objects.filter(
                id__in=audience_ids,
                organization=campaign.organization,
                is_active=True,
            ).select_related('recipient')
            for aud in aud_qs:
                targets.append((aud, aud.recipient))

        if recipient_ids:
            # Must be linked to an active AudienceRecord in this organization to preserve tenant isolation
            aud_qs = AudienceRecord.objects.filter(
                organization=campaign.organization,
                recipient_id__in=recipient_ids,
                is_active=True,
            ).select_related('recipient')
            seen_rcp = set()
            for aud in aud_qs:
                targets.append((aud, aud.recipient))
                seen_rcp.add(str(aud.recipient_id))

            missing = [str(rid) for rid in recipient_ids if str(rid) not in seen_rcp]
            if missing:
                return Response(
                    {"detail": "All target recipients must belong to an active AudienceRecord in your organization."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        if not targets:
            return Response(
                {"detail": "No eligible target recipients found in your active organization."},
                status=status.HTTP_404_NOT_FOUND
            )

        approved_variants = list(
            campaign.contents.filter(approval_status=ContentApprovalStatus.APPROVED)
        )
        approved_by_lang = {}
        for var in approved_variants:
            norm = normalize_language_code(var.language)
            if norm and norm not in approved_by_lang:
                approved_by_lang[norm] = var

        from apps.campaigns.utils import build_campaign_delivery_context, render_campaign_message

        created_records = []
        for aud, rcp in targets:
            pref_lang = normalize_language_code(
                (rcp.preferred_language if rcp else None) or (aud.preferred_language if aud else None)
            ) or 'en'
            resolved_content = approved_by_lang.get(pref_lang, selected_content)
            resolved_lang = normalize_language_code(resolved_content.language) or 'en'

            render_ctx = build_campaign_delivery_context(
                campaign=campaign,
                organization=campaign.organization,
                recipient=rcp,
                audience_record=aud,
                language_code=resolved_lang,
            )
            rendered_subject, rendered_body = render_campaign_message(
                subject=resolved_content.subject,
                body=resolved_content.content,
                context=render_ctx,
                fallback_subject=campaign.title,
            )

            record = CampaignDeliveryRecord.objects.create(
                organization=campaign.organization,
                campaign=campaign,
                campaign_content=resolved_content,
                audience_record=aud,
                recipient=rcp,
                channel_medium='IN_APP_DEMO',
                delivered_language=resolved_lang,
                delivered_subject=rendered_subject,
                delivered_body=rendered_body,
                status='DELIVERED',
                sent_by_membership=membership,
            )
            created_records.append(record)

        return Response({
            'message': f"Successfully delivered demo in-app alert to {len(created_records)} recipient(s).",
            'delivered_count': len(created_records),
            'deliveries': CampaignDeliveryRecordSerializer(created_records, many=True).data,
        }, status=status.HTTP_201_CREATED)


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

