from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.core.permissions import IsRecipientActor
from apps.core.languages import normalize_language_code, get_language_display_name
from apps.campaigns.models import CampaignDeliveryRecord, ContentApprovalStatus
from apps.campaigns.utils import build_campaign_delivery_context, render_campaign_message
from apps.channels.models import ChannelType, DeliveryMediumCode
from apps.distributions.models import DeliveryRecord, DeliveryStatus
from apps.engagement.models import EngagementEvent, EngagementEventType


class RecipientCommunicationsListView(APIView):
    """
    Recipient-scoped inbox for local/demo in-app delivered campaign communications.
    Resolves an APPROVED variant matching the recipient's current preferred_language
    when available, otherwise returns the delivered snapshot honestly.
    """
    permission_classes = [IsRecipientActor]

    def get(self, request):
        recipient = request.user
        preferred_code = normalize_language_code(getattr(recipient, 'preferred_language', 'en')) or 'en'

        participation_events = EngagementEvent.objects.filter(
            recipient=recipient,
            event_type=EngagementEventType.PARTICIPATION,
        ).values_list('delivery_record_id', 'legacy_delivery_record_id')
        acked_m3_ids = {str(m3_id) for m3_id, _ in participation_events if m3_id}
        acked_legacy_ids = {str(leg_id) for _, leg_id in participation_events if leg_id}

        records = (
            CampaignDeliveryRecord.objects.filter(
                Q(recipient=recipient) | Q(audience_record__recipient=recipient)
            )
            .select_related(
                'organization',
                'campaign',
                'campaign_content',
                'audience_record',
                'sent_by_membership__staff_user',
            )
            .prefetch_related('campaign__contents')
            .distinct()
            .order_by('-sent_at')
        )

        items = []
        for rec in records:
            approved_variants = [
                c for c in rec.campaign.contents.all()
                if c.approval_status == ContentApprovalStatus.APPROVED
            ]
            matched_variant = None
            for var in approved_variants:
                if normalize_language_code(var.language) == preferred_code:
                    matched_variant = var
                    break

            if matched_variant:
                raw_subject = matched_variant.subject or rec.campaign.title
                raw_body = matched_variant.content
                display_lang = normalize_language_code(matched_variant.language) or preferred_code
                is_pref_match = True
            else:
                raw_subject = rec.delivered_subject or rec.campaign.title
                raw_body = rec.delivered_body
                display_lang = normalize_language_code(rec.delivered_language) or 'en'
                is_pref_match = (display_lang == preferred_code)

            render_ctx = build_campaign_delivery_context(
                campaign=rec.campaign,
                organization=rec.organization,
                recipient=recipient,
                audience_record=rec.audience_record,
                language_code=display_lang,
            )
            display_subject, display_body = render_campaign_message(
                subject=raw_subject,
                body=raw_body,
                context=render_ctx,
                fallback_subject=rec.campaign.title,
            )

            available_approved_langs = sorted({
                normalize_language_code(v.language)
                for v in approved_variants
                if normalize_language_code(v.language)
            })

            items.append({
                'id': str(rec.id),
                'campaign_id': str(rec.campaign.id),
                'campaign_title': rec.campaign.title,
                'campaign_type': rec.campaign.campaign_type,
                'organization_name': rec.organization.name,
                'channel_medium': rec.channel_medium,
                'subject': display_subject,
                'body': display_body,
                'language': display_lang,
                'language_name': get_language_display_name(display_lang),
                'recipient_preferred_language': preferred_code,
                'recipient_preferred_language_name': get_language_display_name(preferred_code),
                'is_preferred_language_match': is_pref_match,
                'available_approved_languages': available_approved_langs,
                'status': rec.status,
                'sent_at': rec.sent_at,
                'read_at': rec.read_at,
                'is_acknowledged': str(rec.id) in acked_legacy_ids,
            })

        # Also include Stage 2 Web Broadcast / Publishing channel deliveries
        m3_records = (
            DeliveryRecord.objects.filter(
                Q(recipient=recipient) | Q(audience_record__recipient=recipient),
                status__in=[DeliveryStatus.DELIVERED, DeliveryStatus.READ],
            )
            .filter(
                Q(channel__medium_code=DeliveryMediumCode.WEB_BROADCAST)
                | Q(channel__channel_type=ChannelType.PUBLISHING)
            )
            .select_related('organization', 'campaign', 'channel', 'campaign_content', 'audience_record')
            .prefetch_related('campaign__contents')
            .distinct()
            .order_by('-delivered_at', '-created_at')
        )

        for m3 in m3_records:
            approved_variants = [
                c for c in m3.campaign.contents.all()
                if c.approval_status == ContentApprovalStatus.APPROVED
            ]
            matched_variant = None
            for var in approved_variants:
                if normalize_language_code(var.language) == preferred_code:
                    matched_variant = var
                    break

            if matched_variant:
                raw_subject = matched_variant.subject or m3.campaign.title
                raw_body = matched_variant.content
                display_lang = normalize_language_code(matched_variant.language) or preferred_code
                is_pref_match = True
            else:
                raw_subject = m3.rendered_subject or m3.campaign.title
                raw_body = m3.rendered_body
                display_lang = normalize_language_code(m3.delivered_language) or 'en'
                is_pref_match = (display_lang == preferred_code)

            render_ctx = build_campaign_delivery_context(
                campaign=m3.campaign,
                organization=m3.organization,
                recipient=recipient,
                audience_record=m3.audience_record,
                language_code=display_lang,
            )
            display_subject, display_body = render_campaign_message(
                subject=raw_subject,
                body=raw_body,
                context=render_ctx,
                fallback_subject=m3.campaign.title,
            )
            available_approved_langs = sorted({
                normalize_language_code(v.language)
                for v in approved_variants
                if normalize_language_code(v.language)
            })

            items.append({
                'id': str(m3.id),
                'campaign_id': str(m3.campaign.id),
                'campaign_title': m3.campaign.title,
                'campaign_type': m3.campaign.campaign_type,
                'organization_name': m3.organization.name,
                'channel_medium': m3.channel.medium_code or 'WEB_BROADCAST',
                'subject': display_subject,
                'body': display_body,
                'language': display_lang,
                'language_name': get_language_display_name(display_lang),
                'recipient_preferred_language': preferred_code,
                'recipient_preferred_language_name': get_language_display_name(preferred_code),
                'is_preferred_language_match': is_pref_match,
                'available_approved_languages': available_approved_langs,
                'status': m3.status,
                'sent_at': m3.delivered_at or m3.sent_at or m3.queued_at,
                'read_at': m3.read_at,
                'is_acknowledged': str(m3.id) in acked_m3_ids,
            })

        return Response({
            'count': len(items),
            'unread_count': sum(1 for item in items if item['read_at'] is None),
            'results': items,
        })


class RecipientCommunicationMarkReadView(APIView):
    permission_classes = [IsRecipientActor]

    def post(self, request, delivery_id):
        recipient = request.user
        rec = (
            CampaignDeliveryRecord.objects.filter(
                Q(recipient=recipient) | Q(audience_record__recipient=recipient)
            )
            .distinct()
            .filter(id=delivery_id)
            .first()
        )
        if rec:
            if not rec.read_at:
                rec.read_at = timezone.now()
                rec.save(update_fields=['read_at'])
            EngagementEvent.objects.get_or_create(
                recipient=recipient,
                dedup_key=f'open:{rec.id}',
                defaults={
                    'organization': rec.organization,
                    'campaign': rec.campaign,
                    'legacy_delivery_record': rec,
                    'audience_record': rec.audience_record,
                    'event_type': EngagementEventType.OPEN,
                    'metadata': {'channel_medium': rec.channel_medium, 'source': 'portal_mark_read'},
                },
            )
            return Response({'id': str(rec.id), 'read_at': rec.read_at})

        m3 = (
            DeliveryRecord.objects.filter(
                Q(recipient=recipient) | Q(audience_record__recipient=recipient)
            )
            .distinct()
            .filter(id=delivery_id)
            .first()
        )
        if not m3:
            return Response({'detail': 'Communication record not found.'}, status=status.HTTP_404_NOT_FOUND)

        if not m3.read_at:
            m3.read_at = timezone.now()
            m3.status = DeliveryStatus.READ
            m3.save(update_fields=['read_at', 'status', 'updated_at'])
        EngagementEvent.objects.get_or_create(
            recipient=recipient,
            dedup_key=f'open:{m3.id}',
            defaults={
                'organization': m3.organization,
                'campaign': m3.campaign,
                'delivery_record': m3,
                'channel': m3.channel,
                'audience_record': m3.audience_record,
                'event_type': EngagementEventType.OPEN,
                'metadata': {'channel_medium': m3.channel.medium_code or m3.channel.channel_type, 'source': 'portal_mark_read'},
            },
        )
        return Response({'id': str(m3.id), 'read_at': m3.read_at})

