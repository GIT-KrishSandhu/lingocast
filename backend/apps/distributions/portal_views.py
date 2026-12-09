import re
from urllib.parse import urlparse
from django.conf import settings
from django.db import IntegrityError
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.core.permissions import IsRecipientActor
from apps.distributions.models import PushSubscription
from apps.distributions.safety import get_channel_delivery_mode

_BASE64URL_RE = re.compile(r'^[A-Za-z0-9\-_]+=*$')


class PushSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PushSubscription
        fields = [
            'id',
            'endpoint',
            'user_agent',
            'is_active',
            'last_used_at',
            'deactivated_at',
            'deactivation_reason',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


def _validate_subscription_payload(data: dict) -> tuple[dict, str | None]:
    endpoint = str(data.get('endpoint') or '').strip()
    keys = data.get('keys') if isinstance(data.get('keys'), dict) else {}
    p256dh = str(keys.get('p256dh') or data.get('p256dh') or '').strip()
    auth = str(keys.get('auth') or data.get('auth') or '').strip()
    user_agent = str(data.get('user_agent') or '').strip()[:255]

    if not endpoint or len(endpoint) > 1000 or any(ch.isspace() for ch in endpoint):
        return {}, 'A valid push subscription endpoint URL is required.'

    parsed = urlparse(endpoint)
    if parsed.scheme != 'https' or not parsed.netloc:
        return {}, 'Push subscription endpoint must use a valid https:// URL.'

    if len(p256dh) < 16 or len(p256dh) > 255 or not _BASE64URL_RE.match(p256dh):
        return {}, 'Valid p256dh encryption key is required.'

    if len(auth) < 12 or len(auth) > 255 or not _BASE64URL_RE.match(auth):
        return {}, 'Valid auth secret key is required.'

    return {
        'endpoint': endpoint,
        'p256dh': p256dh,
        'auth': auth,
        'user_agent': user_agent,
    }, None


class RecipientPushSubscriptionListCreateView(APIView):
    """
    Authenticated recipient endpoint to inspect Web Push configuration/subscriptions
    and register a browser PushSubscription bound to the current Recipient.
    """
    permission_classes = [IsRecipientActor]

    def get(self, request):
        subscriptions = PushSubscription.objects.filter(recipient=request.user).order_by('-created_at')
        vapid_public_key = getattr(settings, 'VAPID_PUBLIC_KEY', '').strip()
        push_mode = get_channel_delivery_mode('PUSH')
        return Response({
            'vapid_public_key': vapid_public_key,
            'push_configured': bool(vapid_public_key),
            'push_mode': push_mode,
            'active_count': subscriptions.filter(is_active=True).count(),
            'results': PushSubscriptionSerializer(subscriptions, many=True).data,
        })

    def post(self, request):
        cleaned, err = _validate_subscription_payload(request.data or {})
        if err:
            return Response({'detail': err}, status=status.HTTP_400_BAD_REQUEST)

        endpoint = cleaned['endpoint']
        existing_other = PushSubscription.objects.filter(
            endpoint=endpoint,
            is_active=True,
        ).exclude(recipient=request.user).exists()
        if existing_other:
            return Response(
                {'detail': 'This browser push endpoint is already active on another account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            sub = PushSubscription.objects.filter(
                recipient=request.user,
                endpoint=endpoint,
            ).first()
            if sub:
                sub.p256dh = cleaned['p256dh']
                sub.auth = cleaned['auth']
                sub.user_agent = cleaned['user_agent'] or request.META.get('HTTP_USER_AGENT', '')[:255]
                sub.is_active = True
                sub.deactivated_at = None
                sub.deactivation_reason = ''
                sub.save(
                    update_fields=[
                        'p256dh',
                        'auth',
                        'user_agent',
                        'is_active',
                        'deactivated_at',
                        'deactivation_reason',
                        'updated_at',
                    ]
                )
                return Response(PushSubscriptionSerializer(sub).data, status=status.HTTP_200_OK)

            sub = PushSubscription.objects.create(
                recipient=request.user,
                endpoint=endpoint,
                p256dh=cleaned['p256dh'],
                auth=cleaned['auth'],
                user_agent=cleaned['user_agent'] or request.META.get('HTTP_USER_AGENT', '')[:255],
                is_active=True,
            )
            return Response(PushSubscriptionSerializer(sub).data, status=status.HTTP_201_CREATED)
        except IntegrityError:
            return Response(
                {'detail': 'This browser push endpoint is already registered.'},
                status=status.HTTP_400_BAD_REQUEST,
            )


class RecipientPushSubscriptionDeactivateByIdView(APIView):
    """
    Deactivate a specific PushSubscription owned by the authenticated Recipient.
    """
    permission_classes = [IsRecipientActor]

    def delete(self, request, subscription_id):
        sub = PushSubscription.objects.filter(
            id=subscription_id,
            recipient=request.user,
        ).first()
        if not sub:
            return Response(
                {'detail': 'Push subscription not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        if sub.is_active:
            sub.is_active = False
            sub.deactivated_at = timezone.now()
            sub.deactivation_reason = 'USER_DISABLED'
            sub.save(update_fields=['is_active', 'deactivated_at', 'deactivation_reason', 'updated_at'])
        return Response(PushSubscriptionSerializer(sub).data, status=status.HTTP_200_OK)


class RecipientPushSubscriptionDeactivateByEndpointView(APIView):
    """
    Deactivate the current browser's PushSubscription endpoint for the authenticated Recipient.
    """
    permission_classes = [IsRecipientActor]

    def post(self, request):
        endpoint = str((request.data or {}).get('endpoint') or '').strip()
        if not endpoint:
            return Response({'detail': 'endpoint is required.'}, status=status.HTTP_400_BAD_REQUEST)

        qs = PushSubscription.objects.filter(
            recipient=request.user,
            endpoint=endpoint,
            is_active=True,
        )
        now = timezone.now()
        updated = qs.update(
            is_active=False,
            deactivated_at=now,
            deactivation_reason='USER_DISABLED',
            updated_at=now,
        )
        return Response({'deactivated_count': updated}, status=status.HTTP_200_OK)
