from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.core.permissions import IsRecipientActor, IsCommunicationSpecialist, IsCampaignManager
from apps.core.languages import normalize_language_code
from apps.campaigns.models import Campaign, CampaignDeliveryRecord
from apps.channels.models import ChannelSubscription, SubscriptionStatus
from apps.distributions.models import DeliveryRecord, DeliveryStatus
from apps.engagement.models import (
    EngagementEvent,
    EngagementEventType,
    RecipientFeedback,
    FeedbackAnalysis,
    FeedbackAnalysisStatus,
)
from apps.engagement.serializers import (
    EngagementEventCreateSerializer,
    EngagementEventSerializer,
    RecipientFeedbackCreateSerializer,
    RecipientFeedbackSerializer,
    StaffRecipientFeedbackSerializer,
)
from apps.engagement.tasks import analyze_feedback_sentiment
from apps.engagement.analytics import parse_analytics_date_range, build_analytics_payload


def _resolve_recipient_delivery(recipient, delivery_id):
    """
    Returns (delivery_record, legacy_delivery_record) owned by recipient, or (None, None).
    """
    m3 = (
        DeliveryRecord.objects.filter(
            Q(recipient=recipient) | Q(audience_record__recipient=recipient)
        )
        .select_related('organization', 'campaign', 'channel', 'audience_record')
        .distinct()
        .filter(id=delivery_id)
        .first()
    )
    if m3:
        return m3, None

    legacy = (
        CampaignDeliveryRecord.objects.filter(
            Q(recipient=recipient) | Q(audience_record__recipient=recipient)
        )
        .select_related('organization', 'campaign', 'audience_record')
        .distinct()
        .filter(id=delivery_id)
        .first()
    )
    return None, legacy


def _recipient_is_entitled_to_campaign(recipient, campaign: Campaign) -> bool:
    has_m3 = DeliveryRecord.objects.filter(
        Q(recipient=recipient) | Q(audience_record__recipient=recipient),
        campaign=campaign,
    ).exists()
    if has_m3:
        return True
    has_legacy = CampaignDeliveryRecord.objects.filter(
        Q(recipient=recipient) | Q(audience_record__recipient=recipient),
        campaign=campaign,
    ).exists()
    if has_legacy:
        return True
    has_sub = ChannelSubscription.objects.filter(
        recipient=recipient,
        status=SubscriptionStatus.ACTIVE,
        channel__organization_id=campaign.organization_id,
    ).exists()
    return has_sub


def _enqueue_feedback_analysis(feedback_id: str, force: bool = False):
    try:
        analyze_feedback_sentiment.delay(feedback_id, force=force)
    except Exception:
        # Broker outage must never fail feedback persistence
        pass


class RecipientEngagementEventCreateView(APIView):
    permission_classes = [IsRecipientActor]

    def post(self, request):
        serializer = EngagementEventCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        recipient = request.user

        delivery_record = None
        legacy_delivery_record = None
        channel = None
        audience_record = None

        if data.get('delivery_id'):
            delivery_record, legacy_delivery_record = _resolve_recipient_delivery(recipient, data['delivery_id'])
            if not delivery_record and not legacy_delivery_record:
                return Response({'detail': 'Delivery record not found.'}, status=status.HTTP_404_NOT_FOUND)
            target = delivery_record or legacy_delivery_record
            campaign = target.campaign
            organization = target.organization
            audience_record = target.audience_record
            if delivery_record:
                channel = delivery_record.channel
        else:
            campaign = get_object_or_404(Campaign.objects.select_related('organization'), id=data['campaign_id'])
            organization = campaign.organization
            if not _recipient_is_entitled_to_campaign(recipient, campaign):
                return Response(
                    {'detail': 'You are not entitled to record engagement for this campaign.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        dedup_key = data.get('dedup_key')
        if dedup_key:
            existing = EngagementEvent.objects.filter(recipient=recipient, dedup_key=dedup_key).first()
            if existing:
                return Response(EngagementEventSerializer(existing).data, status=status.HTTP_200_OK)

        with transaction.atomic():
            event = EngagementEvent.objects.create(
                organization=organization,
                campaign=campaign,
                delivery_record=delivery_record,
                legacy_delivery_record=legacy_delivery_record,
                channel=channel,
                recipient=recipient,
                audience_record=audience_record,
                event_type=data['event_type'],
                dedup_key=dedup_key,
                metadata=data['metadata'],
            )
            if data['event_type'] == EngagementEventType.OPEN:
                now = timezone.now()
                if delivery_record and not delivery_record.read_at:
                    delivery_record.read_at = now
                    delivery_record.status = DeliveryStatus.READ
                    delivery_record.save(update_fields=['read_at', 'status', 'updated_at'])
                elif legacy_delivery_record and not legacy_delivery_record.read_at:
                    legacy_delivery_record.read_at = now
                    legacy_delivery_record.save(update_fields=['read_at'])

        return Response(EngagementEventSerializer(event).data, status=status.HTTP_201_CREATED)


class RecipientFeedbackListCreateView(APIView):
    permission_classes = [IsRecipientActor]

    def get(self, request):
        qs = (
            RecipientFeedback.objects.filter(recipient=request.user)
            .select_related('campaign', 'organization', 'analysis')
            .order_by('-created_at')
        )
        campaign_id = request.query_params.get('campaign_id')
        if campaign_id:
            qs = qs.filter(campaign_id=campaign_id)
        return Response({
            'count': qs.count(),
            'results': RecipientFeedbackSerializer(qs, many=True).data,
        })

    def post(self, request):
        serializer = RecipientFeedbackCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        recipient = request.user

        delivery_record = None
        legacy_delivery_record = None
        audience_record = None
        channel = None

        if data.get('delivery_id'):
            delivery_record, legacy_delivery_record = _resolve_recipient_delivery(recipient, data['delivery_id'])
            if not delivery_record and not legacy_delivery_record:
                return Response({'detail': 'Delivery record not found.'}, status=status.HTTP_404_NOT_FOUND)
            target = delivery_record or legacy_delivery_record
            campaign = target.campaign
            organization = target.organization
            audience_record = target.audience_record
            if delivery_record:
                channel = delivery_record.channel
            if data.get('campaign_id') and str(campaign.id) != str(data['campaign_id']):
                return Response(
                    {'detail': 'Delivery record does not belong to the specified campaign.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            campaign = get_object_or_404(Campaign.objects.select_related('organization'), id=data['campaign_id'])
            organization = campaign.organization
            if not _recipient_is_entitled_to_campaign(recipient, campaign):
                return Response(
                    {'detail': 'You are not entitled to submit feedback for this campaign.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        sub_id = data.get('client_submission_id')
        if sub_id:
            existing = (
                RecipientFeedback.objects.filter(recipient=recipient, client_submission_id=sub_id)
                .select_related('campaign', 'organization', 'analysis')
                .first()
            )
            if existing:
                return Response(RecipientFeedbackSerializer(existing).data, status=status.HTTP_200_OK)

        lang = normalize_language_code(data.get('language') or getattr(recipient, 'preferred_language', 'en')) or 'en'
        has_comment = bool(data['comment'])

        with transaction.atomic():
            feedback = RecipientFeedback.objects.create(
                organization=organization,
                campaign=campaign,
                recipient=recipient,
                delivery_record=delivery_record,
                legacy_delivery_record=legacy_delivery_record,
                category=data['category'],
                comment=data['comment'],
                language=lang,
                client_submission_id=sub_id,
            )
            FeedbackAnalysis.objects.create(
                feedback=feedback,
                status=FeedbackAnalysisStatus.PENDING if has_comment else FeedbackAnalysisStatus.SKIPPED,
                error_message='' if has_comment else 'No free-text comment provided.',
                analyzed_at=None if has_comment else timezone.now(),
            )
            EngagementEvent.objects.create(
                organization=organization,
                campaign=campaign,
                delivery_record=delivery_record,
                legacy_delivery_record=legacy_delivery_record,
                channel=channel,
                recipient=recipient,
                audience_record=audience_record,
                event_type=EngagementEventType.RESPONSE,
                dedup_key=f'feedback-response:{feedback.id}',
                metadata={'category': data['category'], 'language': lang},
            )
            if has_comment:
                transaction.on_commit(lambda fid=str(feedback.id): _enqueue_feedback_analysis(fid))

        feedback.refresh_from_db()
        return Response(RecipientFeedbackSerializer(feedback).data, status=status.HTTP_201_CREATED)


class RecipientFeedbackDetailView(APIView):
    permission_classes = [IsRecipientActor]

    def get(self, request, feedback_id):
        feedback = get_object_or_404(
            RecipientFeedback.objects.select_related('campaign', 'organization', 'analysis'),
            id=feedback_id,
            recipient=request.user,
        )
        return Response(RecipientFeedbackSerializer(feedback).data)


class CampaignFeedbackListView(APIView):
    permission_classes = [IsCommunicationSpecialist]

    def get(self, request, campaign_id):
        campaign = get_object_or_404(
            Campaign,
            id=campaign_id,
            organization=request.active_organization,
        )
        qs = (
            RecipientFeedback.objects.filter(
                organization=request.active_organization,
                campaign=campaign,
            )
            .select_related('campaign', 'organization', 'recipient', 'analysis')
            .order_by('-created_at')
        )
        category = request.query_params.get('category')
        if category:
            qs = qs.filter(category=category)
        sentiment = request.query_params.get('sentiment')
        if sentiment:
            qs = qs.filter(analysis__sentiment_label=sentiment)

        return Response({
            'count': qs.count(),
            'results': StaffRecipientFeedbackSerializer(qs, many=True).data,
        })


class CampaignEngagementListView(APIView):
    permission_classes = [IsCommunicationSpecialist]

    def get(self, request, campaign_id):
        campaign = get_object_or_404(
            Campaign,
            id=campaign_id,
            organization=request.active_organization,
        )
        qs = (
            EngagementEvent.objects.filter(
                organization=request.active_organization,
                campaign=campaign,
            )
            .select_related('campaign', 'channel', 'legacy_delivery_record')
            .order_by('-occurred_at', '-created_at')
        )
        event_type = request.query_params.get('event_type')
        if event_type:
            qs = qs.filter(event_type=event_type)

        return Response({
            'count': qs.count(),
            'results': EngagementEventSerializer(qs, many=True).data,
        })


class StaffFeedbackAnalyzeView(APIView):
    permission_classes = [IsCampaignManager]

    def post(self, request, feedback_id):
        feedback = get_object_or_404(
            RecipientFeedback.objects.select_related('analysis'),
            id=feedback_id,
            organization=request.active_organization,
        )
        force = bool(request.data.get('force', False))
        _enqueue_feedback_analysis(str(feedback.id), force=force)
        return Response(
            {
                'feedback_id': str(feedback.id),
                'status': getattr(getattr(feedback, 'analysis', None), 'status', FeedbackAnalysisStatus.PENDING),
                'queued': True,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class OrganizationAnalyticsView(APIView):
    permission_classes = [IsCommunicationSpecialist]

    def get(self, request):
        start_dt, end_dt = parse_analytics_date_range(
            request.query_params.get('start_date'),
            request.query_params.get('end_date'),
        )
        campaign = None
        campaign_id = request.query_params.get('campaign_id')
        if campaign_id:
            campaign = get_object_or_404(
                Campaign,
                id=campaign_id,
                organization=request.active_organization,
            )
        payload = build_analytics_payload(
            organization=request.active_organization,
            campaign=campaign,
            start_dt=start_dt,
            end_dt=end_dt,
        )
        return Response(payload)


class CampaignAnalyticsView(APIView):
    permission_classes = [IsCommunicationSpecialist]

    def get(self, request, campaign_id):
        campaign = get_object_or_404(
            Campaign,
            id=campaign_id,
            organization=request.active_organization,
        )
        start_dt, end_dt = parse_analytics_date_range(
            request.query_params.get('start_date'),
            request.query_params.get('end_date'),
        )
        payload = build_analytics_payload(
            organization=request.active_organization,
            campaign=campaign,
            start_dt=start_dt,
            end_dt=end_dt,
        )
        return Response(payload)
