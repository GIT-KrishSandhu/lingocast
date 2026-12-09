from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.core.permissions import IsStaffActor, IsCampaignManager
from apps.campaigns.models import Campaign, CampaignStatus, ContentApprovalStatus
from apps.channels.models import Channel, ChannelStatus, ChannelType
from apps.distributions.models import (
    DistributionJob,
    DistributionJobStatus,
    DeliveryRecord,
)
from apps.distributions.serializers import (
    CreateDistributionJobSerializer,
    RescheduleDistributionJobSerializer,
    DistributionJobSerializer,
    DeliveryRecordSerializer,
    DeliveryAttemptSerializer,
)
from apps.distributions.tasks import execute_distribution_job


class CampaignDistributionListCreateView(APIView):
    """
    GET  /api/v1/campaigns/<campaign_id>/distributions/
    POST /api/v1/campaigns/<campaign_id>/distributions/
    Only Organization Admins and Campaign Managers can initiate distributions.
    """
    permission_classes = [IsStaffActor, IsCampaignManager]

    def _get_campaign(self, request, campaign_id):
        active_org = getattr(request, 'active_organization', None)
        try:
            return Campaign.objects.get(id=campaign_id, organization=active_org)
        except Campaign.DoesNotExist:
            return None

    def get(self, request, campaign_id):
        campaign = self._get_campaign(request, campaign_id)
        if not campaign:
            return Response({'detail': 'Campaign not found.'}, status=status.HTTP_404_NOT_FOUND)
        jobs = (
            DistributionJob.objects.filter(campaign=campaign, organization=campaign.organization)
            .prefetch_related('channels')
            .select_related('campaign', 'created_by_membership__staff_user')
        )
        return Response(DistributionJobSerializer(jobs, many=True).data)

    def post(self, request, campaign_id):
        campaign = self._get_campaign(request, campaign_id)
        if not campaign:
            return Response({'detail': 'Campaign not found.'}, status=status.HTTP_404_NOT_FOUND)

        active_org = request.active_organization
        membership = request.active_membership

        if campaign.status not in (
            CampaignStatus.APPROVED,
            CampaignStatus.SCHEDULED,
            CampaignStatus.RUNNING,
        ):
            return Response(
                {'detail': 'Only APPROVED campaigns may be distributed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not campaign.contents.filter(approval_status=ContentApprovalStatus.APPROVED).exists():
            return Response(
                {'detail': 'Campaign must have at least one APPROVED content variant before distribution.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = CreateDistributionJobSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        idempotency_key = serializer.validated_data.get('idempotency_key') or None
        if idempotency_key:
            existing = DistributionJob.objects.filter(
                organization=active_org,
                idempotency_key=idempotency_key,
            ).first()
            if existing:
                return Response(DistributionJobSerializer(existing).data, status=status.HTTP_200_OK)

        channel_ids = serializer.validated_data['channel_ids']
        channels = list(
            Channel.objects.filter(
                id__in=channel_ids,
                status=ChannelStatus.ACTIVE,
            ).filter(
                Q(channel_type=ChannelType.DELIVERY_MEDIUM)
                | Q(channel_type=ChannelType.PUBLISHING, organization=active_org)
            )
        )
        if len(channels) != len(set(channel_ids)):
            raise ValidationError({'channel_ids': 'One or more channels are invalid, inactive, or outside your organization.'})

        scheduled_at = serializer.validated_data.get('scheduled_at')
        is_future = bool(scheduled_at and scheduled_at > timezone.now())

        whatsapp_template = serializer.validated_data.get('whatsapp_template')
        execution_context = {'whatsapp_template': whatsapp_template} if whatsapp_template else {}

        job = DistributionJob.objects.create(
            organization=active_org,
            campaign=campaign,
            created_by_membership=membership,
            status=DistributionJobStatus.SCHEDULED if is_future else DistributionJobStatus.QUEUED,
            scheduled_at=scheduled_at,
            idempotency_key=idempotency_key,
            simulation_mode=serializer.validated_data.get('simulation_mode', 'NORMAL'),
            execution_context=execution_context,
        )
        job.channels.set(channels)

        if is_future:
            if campaign.status == CampaignStatus.APPROVED:
                campaign.status = CampaignStatus.SCHEDULED
                campaign.save(update_fields=['status', 'updated_at'])
            async_res = execute_distribution_job.apply_async(args=[str(job.id)], eta=scheduled_at)
        else:
            async_res = execute_distribution_job.delay(str(job.id))

        job.celery_task_id = async_res.id or ''
        job.save(update_fields=['celery_task_id', 'updated_at'])

        return Response(DistributionJobSerializer(job).data, status=status.HTTP_201_CREATED)


class DistributionJobViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Staff endpoints for listing, inspecting, cancelling, and rescheduling DistributionJobs,
    plus viewing DeliveryRecords and DeliveryAttempts.
    """
    serializer_class = DistributionJobSerializer
    permission_classes = [IsStaffActor, IsCampaignManager]

    def get_queryset(self):
        active_org = getattr(self.request, 'active_organization', None)
        if not active_org:
            return DistributionJob.objects.none()
        return (
            DistributionJob.objects.filter(organization=active_org)
            .prefetch_related('channels')
            .select_related('campaign', 'created_by_membership__staff_user')
        )

    @action(detail=True, methods=['get'], url_path='deliveries')
    def deliveries(self, request, pk=None):
        job = self.get_object()
        qs = job.delivery_records.select_related('channel', 'audience_record', 'recipient').all()

        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        lang_filter = request.query_params.get('language')
        if lang_filter:
            qs = qs.filter(delivered_language=lang_filter)

        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(DeliveryRecordSerializer(page, many=True).data)
        return Response(DeliveryRecordSerializer(qs, many=True).data)

    @action(detail=True, methods=['get'], url_path=r'deliveries/(?P<delivery_id>[^/.]+)/attempts')
    def delivery_attempts(self, request, pk=None, delivery_id=None):
        job = self.get_object()
        try:
            record = job.delivery_records.get(id=delivery_id)
        except DeliveryRecord.DoesNotExist:
            return Response({'detail': 'Delivery record not found.'}, status=status.HTTP_404_NOT_FOUND)
        attempts = record.attempts.all()
        return Response(DeliveryAttemptSerializer(attempts, many=True).data)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        job = self.get_object()
        if job.status not in (DistributionJobStatus.QUEUED, DistributionJobStatus.SCHEDULED):
            return Response(
                {'detail': f'Cannot cancel job in {job.status} state.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        job.status = DistributionJobStatus.CANCELLED
        job.cancelled_at = timezone.now()
        job.save(update_fields=['status', 'cancelled_at', 'updated_at'])
        return Response(DistributionJobSerializer(job).data)

    @action(detail=True, methods=['post'], url_path='reschedule')
    def reschedule(self, request, pk=None):
        job = self.get_object()
        if job.status not in (DistributionJobStatus.QUEUED, DistributionJobStatus.SCHEDULED):
            return Response(
                {'detail': f'Cannot reschedule job in {job.status} state.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = RescheduleDistributionJobSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_dt = serializer.validated_data['scheduled_at']

        job.scheduled_at = new_dt
        job.status = DistributionJobStatus.SCHEDULED
        async_res = execute_distribution_job.apply_async(args=[str(job.id)], eta=new_dt)
        job.celery_task_id = async_res.id or ''
        job.save(update_fields=['scheduled_at', 'status', 'celery_task_id', 'updated_at'])
        return Response(DistributionJobSerializer(job).data)
