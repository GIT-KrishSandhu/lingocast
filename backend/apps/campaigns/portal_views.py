from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.core.permissions import IsRecipientActor
from apps.core.languages import normalize_language_code, get_language_display_name
from apps.campaigns.models import CampaignDeliveryRecord, ContentApprovalStatus
from apps.campaigns.utils import build_campaign_delivery_context, render_campaign_message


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
        try:
            rec = CampaignDeliveryRecord.objects.filter(
                Q(recipient=recipient) | Q(audience_record__recipient=recipient)
            ).distinct().get(id=delivery_id)
        except CampaignDeliveryRecord.DoesNotExist:
            return Response({'detail': 'Communication record not found.'}, status=status.HTTP_404_NOT_FOUND)

        if not rec.read_at:
            rec.read_at = timezone.now()
            rec.save(update_fields=['read_at'])

        return Response({'id': str(rec.id), 'read_at': rec.read_at})

