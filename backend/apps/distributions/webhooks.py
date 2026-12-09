from datetime import datetime, timezone as dt_timezone
import hashlib
import hmac
import json
import logging
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.channels.models import DeliveryMediumCode
from apps.distributions.models import DeliveryRecord, DeliveryStatus, DistributionJob

logger = logging.getLogger("lingocast.apps.distributions.webhooks")

_STATUS_RANK = {
    DeliveryStatus.QUEUED: 0,
    DeliveryStatus.SENT: 1,
    DeliveryStatus.DELIVERED: 2,
    DeliveryStatus.READ: 3,
}


def _parse_meta_timestamp(raw_ts) -> datetime:
    try:
        epoch = int(str(raw_ts).strip())
        return datetime.fromtimestamp(epoch, tz=dt_timezone.utc)
    except (TypeError, ValueError, OSError):
        return timezone.now()


def _verify_hub_signature(raw_body: bytes, signature_header: str, app_secret: str) -> bool:
    if not app_secret or not signature_header or not signature_header.startswith('sha256='):
        return False
    expected = 'sha256=' + hmac.new(
        app_secret.encode('utf-8'),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


class WhatsAppWebhookView(APIView):
    """
    Official Meta WhatsApp Business Cloud API Webhook receiver:
    - GET: hub.challenge subscription verification
    - POST: X-Hub-Signature-256 verified delivery/read/failure status callbacks
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        mode = request.query_params.get('hub.mode', '')
        token = request.query_params.get('hub.verify_token', '')
        challenge = request.query_params.get('hub.challenge', '')

        expected_token = str(getattr(settings, 'WHATSAPP_WEBHOOK_VERIFY_TOKEN', '') or '').strip()
        if not expected_token or mode != 'subscribe' or not hmac.compare_digest(token, expected_token):
            return Response({'detail': 'Webhook verification failed.'}, status=status.HTTP_403_FORBIDDEN)

        return HttpResponse(challenge, content_type='text/plain', status=status.HTTP_200_OK)

    def post(self, request):
        app_secret = str(getattr(settings, 'WHATSAPP_APP_SECRET', '') or '').strip()
        signature_header = request.META.get('HTTP_X_HUB_SIGNATURE_256', '')

        if not _verify_hub_signature(request.body, signature_header, app_secret):
            logger.warning("Rejected WhatsApp webhook POST: invalid or missing X-Hub-Signature-256.")
            return Response({'detail': 'Invalid webhook signature.'}, status=status.HTTP_403_FORBIDDEN)

        try:
            payload = json.loads(request.body.decode('utf-8')) if request.body else {}
        except (ValueError, UnicodeDecodeError):
            return Response({'detail': 'Invalid JSON payload.'}, status=status.HTTP_400_BAD_REQUEST)

        if not isinstance(payload, dict):
            return Response({'detail': 'Invalid webhook payload structure.'}, status=status.HTTP_400_BAD_REQUEST)

        affected_job_ids: set = set()
        processed_count = 0

        entries = payload.get('entry') if isinstance(payload.get('entry'), list) else []
        for entry in entries:
            changes = entry.get('changes') if isinstance(entry, dict) and isinstance(entry.get('changes'), list) else []
            for change in changes:
                value = change.get('value') if isinstance(change, dict) and isinstance(change.get('value'), dict) else {}
                statuses = value.get('statuses') if isinstance(value.get('statuses'), list) else []
                for item in statuses:
                    if not isinstance(item, dict):
                        continue
                    wamid = str(item.get('id') or '').strip()
                    wa_status = str(item.get('status') or '').strip().lower()
                    if not wamid or not wa_status:
                        continue

                    event_dt = _parse_meta_timestamp(item.get('timestamp'))
                    with transaction.atomic():
                        record = (
                            DeliveryRecord.objects.select_for_update()
                            .filter(
                                provider_reference=wamid,
                                channel__medium_code=DeliveryMediumCode.WHATSAPP,
                            )
                            .first()
                        )
                        if not record:
                            continue

                        changed = self._apply_status_update(record, wa_status, event_dt, item)
                        if changed:
                            affected_job_ids.add(record.distribution_job_id)
                        processed_count += 1

        for job_id in affected_job_ids:
            job = DistributionJob.objects.filter(id=job_id).first()
            if job:
                job.refresh_counters()

        return Response({'status': 'ok', 'processed': processed_count}, status=status.HTTP_200_OK)

    @staticmethod
    def _apply_status_update(record: DeliveryRecord, wa_status: str, event_dt: datetime, item: dict) -> bool:
        current_rank = _STATUS_RANK.get(record.status)

        if wa_status == 'sent':
            if current_rank is not None and current_rank < _STATUS_RANK[DeliveryStatus.SENT]:
                record.status = DeliveryStatus.SENT
                record.sent_at = record.sent_at or event_dt
                record.save(update_fields=['status', 'sent_at', 'updated_at'])
                return True
            return False

        if wa_status == 'delivered':
            if current_rank is not None and current_rank < _STATUS_RANK[DeliveryStatus.DELIVERED]:
                record.status = DeliveryStatus.DELIVERED
                record.sent_at = record.sent_at or event_dt
                record.delivered_at = record.delivered_at or event_dt
                record.save(update_fields=['status', 'sent_at', 'delivered_at', 'updated_at'])
                return True
            if record.status == DeliveryStatus.READ and not record.delivered_at:
                record.delivered_at = event_dt
                record.save(update_fields=['delivered_at', 'updated_at'])
                return True
            return False

        if wa_status == 'read':
            if current_rank is not None and current_rank < _STATUS_RANK[DeliveryStatus.READ]:
                record.status = DeliveryStatus.READ
                record.sent_at = record.sent_at or event_dt
                record.delivered_at = record.delivered_at or event_dt
                record.read_at = record.read_at or event_dt
                record.save(update_fields=['status', 'sent_at', 'delivered_at', 'read_at', 'updated_at'])
                return True
            return False

        if wa_status == 'failed':
            # Never regress a confirmed delivered or read message.
            if record.status in (DeliveryStatus.DELIVERED, DeliveryStatus.READ, DeliveryStatus.FAILED, DeliveryStatus.BOUNCED):
                return False

            errors = item.get('errors') if isinstance(item.get('errors'), list) else []
            first_err = errors[0] if errors and isinstance(errors[0], dict) else {}
            err_code = str(first_err.get('code') or 'WHATSAPP_WEBHOOK_FAILED')[:100]

            record.status = DeliveryStatus.FAILED
            record.failed_at = record.failed_at or event_dt
            record.error_code = err_code
            record.error_message = f'WhatsApp delivery failed (provider code {err_code}).'
            record.save(update_fields=['status', 'failed_at', 'error_code', 'error_message', 'updated_at'])
            return True

        return False
