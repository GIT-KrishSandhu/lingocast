from datetime import timedelta
from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.core.permissions import IsStaffActor, IsCampaignManager, IsRecipientActor
from apps.authentication.models import Recipient
from apps.channels.models import (
    Channel,
    ChannelSubscription,
    ChannelInvitation,
    ChannelType,
    ChannelVisibility,
    ChannelStatus,
    SubscriptionStatus,
    InvitationStatus,
)
from apps.channels.serializers import (
    ChannelSerializer,
    PublishingChannelCreateUpdateSerializer,
    RecipientChannelSerializer,
    ChannelSubscriptionSerializer,
    ChannelInvitationSerializer,
    CreateChannelInvitationSerializer,
)


class ChannelDirectoryView(APIView):
    """
    GET /api/v1/channels/
    Returns platform delivery mediums + active organization's publishing channels.
    """
    permission_classes = [IsStaffActor]

    def get(self, request):
        active_org = getattr(request, 'active_organization', None)
        qs = Channel.objects.filter(
            Q(channel_type=ChannelType.DELIVERY_MEDIUM)
            | Q(channel_type=ChannelType.PUBLISHING, organization=active_org)
        ).select_related('organization').order_by('channel_type', 'name')
        return Response(ChannelSerializer(qs, many=True).data)


class PublishingChannelViewSet(viewsets.ModelViewSet):
    """
    Staff CRUD for organization-owned publishing channels + private channel invitations.
    """
    permission_classes = [IsStaffActor, IsCampaignManager]

    def get_queryset(self):
        active_org = getattr(self.request, 'active_organization', None)
        if not active_org:
            return Channel.objects.none()
        return Channel.objects.filter(
            organization=active_org,
            channel_type=ChannelType.PUBLISHING,
        ).select_related('organization').order_by('name')

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return PublishingChannelCreateUpdateSerializer
        return ChannelSerializer

    def create(self, request, *args, **kwargs):
        active_org = getattr(request, 'active_organization', None)
        membership = getattr(request, 'active_membership', None)
        serializer = PublishingChannelCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        channel = Channel.objects.create(
            organization=active_org,
            channel_type=ChannelType.PUBLISHING,
            created_by_membership=membership,
            **serializer.validated_data,
        )
        return Response(ChannelSerializer(channel).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = PublishingChannelCreateUpdateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        for attr, val in serializer.validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        return Response(ChannelSerializer(instance).data)

    def destroy(self, request, *args, **kwargs):
        """Soft-deactivate publishing channel to preserve subscription and audit history."""
        instance = self.get_object()
        instance.status = ChannelStatus.INACTIVE
        instance.save(update_fields=['status', 'updated_at'])
        return Response(ChannelSerializer(instance).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get', 'post'], url_path='invitations')
    def invitations(self, request, pk=None):
        channel = self.get_object()
        membership = getattr(request, 'active_membership', None)

        if request.method == 'GET':
            qs = channel.invitations.all()
            return Response(ChannelInvitationSerializer(qs, many=True).data)

        serializer = CreateChannelInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitee_email = serializer.validated_data['invitee_email'].lower().strip()
        expires_days = serializer.validated_data['expires_in_days']

        matched_recipient = Recipient.objects.filter(email=invitee_email).first()
        raw_token, token_hash = ChannelInvitation.generate_token_pair()

        invite = ChannelInvitation.objects.create(
            channel=channel,
            recipient=matched_recipient,
            invitee_email=invitee_email,
            token_hash=token_hash,
            invited_by_membership=membership,
            expires_at=timezone.now() + timedelta(days=expires_days),
        )
        data = ChannelInvitationSerializer(invite).data
        data['invitation_token'] = raw_token
        return Response(data, status=status.HTTP_201_CREATED)


class RecipientChannelDiscoveryView(APIView):
    """
    GET /api/v1/portal/channels/
    Lists active PUBLIC publishing channels + PRIVATE channels only if the recipient
    already has an active subscription or pending non-expired invitation.
    """
    permission_classes = [IsRecipientActor]

    def get(self, request):
        recipient = request.user
        now = timezone.now()

        invited_channel_ids = ChannelInvitation.objects.filter(
            Q(recipient=recipient) | Q(invitee_email=recipient.email.lower()),
            status=InvitationStatus.PENDING,
            expires_at__gt=now,
        ).values_list('channel_id', flat=True)

        subscribed_channel_ids = ChannelSubscription.objects.filter(
            recipient=recipient,
            status=SubscriptionStatus.ACTIVE,
        ).values_list('channel_id', flat=True)

        channels = (
            Channel.objects.filter(
                channel_type=ChannelType.PUBLISHING,
                status=ChannelStatus.ACTIVE,
            )
            .filter(
                Q(visibility=ChannelVisibility.PUBLIC)
                | Q(id__in=invited_channel_ids)
                | Q(id__in=subscribed_channel_ids)
            )
            .select_related('organization')
            .distinct()
            .order_by('organization__name', 'name')
        )

        subs = ChannelSubscription.objects.filter(recipient=recipient)
        sub_map = {str(s.channel_id): s for s in subs}

        serializer = RecipientChannelSerializer(channels, many=True, context={'sub_map': sub_map})
        return Response({'count': len(serializer.data), 'results': serializer.data})


class RecipientSubscriptionListCreateView(APIView):
    """
    GET /api/v1/portal/subscriptions/
    POST /api/v1/portal/subscriptions/ {"channel_id": "..."}
    """
    permission_classes = [IsRecipientActor]

    def get(self, request):
        subs = (
            ChannelSubscription.objects.filter(recipient=request.user)
            .select_related('channel', 'channel__organization')
            .order_by('-subscribed_at')
        )
        return Response({
            'count': subs.count(),
            'active_count': subs.filter(status=SubscriptionStatus.ACTIVE).count(),
            'results': ChannelSubscriptionSerializer(subs, many=True).data,
        })

    def post(self, request):
        recipient = request.user
        channel_id = request.data.get('channel_id')
        if not channel_id:
            return Response({'detail': 'channel_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            channel = Channel.objects.get(
                id=channel_id,
                channel_type=ChannelType.PUBLISHING,
                status=ChannelStatus.ACTIVE,
            )
        except Channel.DoesNotExist:
            return Response({'detail': 'Active publishing channel not found.'}, status=status.HTTP_404_NOT_FOUND)

        if channel.visibility == ChannelVisibility.PRIVATE:
            has_accepted_invite = ChannelInvitation.objects.filter(
                channel=channel,
                invitee_email=recipient.email.lower(),
                status=InvitationStatus.ACCEPTED,
            ).exists()
            if not has_accepted_invite:
                raise PermissionDenied("Private channels require an accepted invitation before subscribing.")

        sub, created = ChannelSubscription.objects.get_or_create(
            channel=channel,
            recipient=recipient,
            defaults={'status': SubscriptionStatus.ACTIVE, 'subscribed_at': timezone.now()},
        )
        if not created and sub.status != SubscriptionStatus.ACTIVE:
            sub.status = SubscriptionStatus.ACTIVE
            sub.subscribed_at = timezone.now()
            sub.unsubscribed_at = None
            sub.save(update_fields=['status', 'subscribed_at', 'unsubscribed_at', 'updated_at'])

        return Response(
            ChannelSubscriptionSerializer(sub).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class RecipientUnsubscribeView(APIView):
    """POST /api/v1/portal/subscriptions/<channel_id>/unsubscribe/"""
    permission_classes = [IsRecipientActor]

    def post(self, request, channel_id):
        try:
            sub = ChannelSubscription.objects.get(channel_id=channel_id, recipient=request.user)
        except ChannelSubscription.DoesNotExist:
            return Response({'detail': 'Subscription not found.'}, status=status.HTTP_404_NOT_FOUND)

        sub.status = SubscriptionStatus.UNSUBSCRIBED
        sub.unsubscribed_at = timezone.now()
        sub.save(update_fields=['status', 'unsubscribed_at', 'updated_at'])
        return Response(ChannelSubscriptionSerializer(sub).data)


class RecipientInvitationListView(APIView):
    """GET /api/v1/portal/invitations/"""
    permission_classes = [IsRecipientActor]

    def get(self, request):
        recipient = request.user
        now = timezone.now()
        invites = (
            ChannelInvitation.objects.filter(
                Q(recipient=recipient) | Q(invitee_email=recipient.email.lower()),
                status=InvitationStatus.PENDING,
                expires_at__gt=now,
                channel__status=ChannelStatus.ACTIVE,
            )
            .select_related('channel', 'channel__organization')
            .distinct()
            .order_by('-created_at')
        )
        return Response({
            'count': invites.count(),
            'results': ChannelInvitationSerializer(invites, many=True).data,
        })


class RecipientInvitationAcceptView(APIView):
    """
    POST /api/v1/portal/invitations/accept/
    Accepts by invitation_id or raw token; verifies matching recipient email & non-expired.
    """
    permission_classes = [IsRecipientActor]

    def post(self, request):
        recipient = request.user
        invitation_id = request.data.get('invitation_id')
        raw_token = request.data.get('token')

        if not invitation_id and not raw_token:
            return Response(
                {'detail': 'Provide invitation_id or token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = ChannelInvitation.objects.select_related('channel', 'channel__organization')
        try:
            if invitation_id:
                invite = qs.get(id=invitation_id)
            else:
                invite = qs.get(token_hash=ChannelInvitation.hash_token(raw_token))
        except ChannelInvitation.DoesNotExist:
            return Response({'detail': 'Channel invitation not found.'}, status=status.HTTP_404_NOT_FOUND)

        if invite.invitee_email.lower() != recipient.email.lower():
            raise PermissionDenied("This invitation was issued to a different email address.")

        if invite.status != InvitationStatus.PENDING:
            return Response({'detail': f'Invitation is already {invite.status}.'}, status=status.HTTP_400_BAD_REQUEST)

        if invite.is_expired:
            invite.status = InvitationStatus.EXPIRED
            invite.save(update_fields=['status', 'updated_at'])
            return Response({'detail': 'Invitation has expired.'}, status=status.HTTP_400_BAD_REQUEST)

        invite.recipient = recipient
        invite.status = InvitationStatus.ACCEPTED
        invite.accepted_at = timezone.now()
        invite.save(update_fields=['recipient', 'status', 'accepted_at', 'updated_at'])

        sub, created = ChannelSubscription.objects.get_or_create(
            channel=invite.channel,
            recipient=recipient,
            defaults={'status': SubscriptionStatus.ACTIVE, 'subscribed_at': timezone.now()},
        )
        if not created and sub.status != SubscriptionStatus.ACTIVE:
            sub.status = SubscriptionStatus.ACTIVE
            sub.subscribed_at = timezone.now()
            sub.unsubscribed_at = None
            sub.save(update_fields=['status', 'subscribed_at', 'unsubscribed_at', 'updated_at'])

        return Response({
            'invitation': ChannelInvitationSerializer(invite).data,
            'subscription': ChannelSubscriptionSerializer(sub).data,
        })


class RecipientInvitationDeclineView(APIView):
    """POST /api/v1/portal/invitations/<invitation_id>/decline/"""
    permission_classes = [IsRecipientActor]

    def post(self, request, invitation_id):
        recipient = request.user
        try:
            invite = ChannelInvitation.objects.get(id=invitation_id)
        except ChannelInvitation.DoesNotExist:
            return Response({'detail': 'Channel invitation not found.'}, status=status.HTTP_404_NOT_FOUND)

        if invite.invitee_email.lower() != recipient.email.lower():
            raise PermissionDenied("This invitation was issued to a different email address.")

        if invite.status == InvitationStatus.PENDING:
            invite.status = InvitationStatus.DECLINED
            invite.save(update_fields=['status', 'updated_at'])

        return Response(ChannelInvitationSerializer(invite).data)
