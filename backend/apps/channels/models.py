import hashlib
import secrets
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from apps.core.models import TimeStampedUUIDModel
from apps.organizations.models import Organization, OrganizationMembership
from apps.authentication.models import Recipient


class ChannelType(models.TextChoices):
    PUBLISHING = 'PUBLISHING', 'Publishing Channel'
    DELIVERY_MEDIUM = 'DELIVERY_MEDIUM', 'Platform Delivery Medium'


class DeliveryMediumCode(models.TextChoices):
    EMAIL = 'EMAIL', 'Email'
    SMS = 'SMS', 'SMS'
    WHATSAPP = 'WHATSAPP', 'WhatsApp Business API'
    PUSH = 'PUSH', 'Push Notifications'
    WEB_BROADCAST = 'WEB_BROADCAST', 'Web Broadcast'


class ChannelVisibility(models.TextChoices):
    PUBLIC = 'PUBLIC', 'Public'
    PRIVATE = 'PRIVATE', 'Private'


class ChannelStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    INACTIVE = 'INACTIVE', 'Inactive'


class Channel(TimeStampedUUIDModel):
    """
    Unified channel entity representing both organization-owned publishing channels
    (PUBLIC/PRIVATE) and platform-defined delivery mediums (EMAIL, SMS, WHATSAPP, PUSH, WEB_BROADCAST).
    """
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='channels',
        db_index=True,
    )
    channel_type = models.CharField(
        max_length=20,
        choices=ChannelType.choices,
        default=ChannelType.PUBLISHING,
        db_index=True,
    )
    medium_code = models.CharField(
        max_length=20,
        choices=DeliveryMediumCode.choices,
        null=True,
        blank=True,
        db_index=True,
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    visibility = models.CharField(
        max_length=20,
        choices=ChannelVisibility.choices,
        null=True,
        blank=True,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=ChannelStatus.choices,
        default=ChannelStatus.ACTIVE,
        db_index=True,
    )
    configuration = models.JSONField(default=dict, blank=True)
    created_by_membership = models.ForeignKey(
        OrganizationMembership,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_channels',
    )

    class Meta:
        db_table = 'channels'
        ordering = ['channel_type', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['medium_code'],
                condition=models.Q(channel_type='DELIVERY_MEDIUM'),
                name='unique_platform_delivery_medium_code',
            ),
        ]

    def clean(self):
        super().clean()
        if self.channel_type == ChannelType.PUBLISHING:
            if not self.organization_id:
                raise ValidationError('Publishing channels must belong to an organization.')
            if not self.visibility:
                self.visibility = ChannelVisibility.PUBLIC
        elif self.channel_type == ChannelType.DELIVERY_MEDIUM:
            if self.organization_id is not None:
                raise ValidationError('Platform delivery mediums cannot belong to a specific organization.')
            if not self.medium_code:
                raise ValidationError('Platform delivery mediums require a medium_code.')
            self.visibility = None

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        if self.channel_type == ChannelType.DELIVERY_MEDIUM:
            return f"[Medium] {self.name} ({self.medium_code})"
        org_label = self.organization.name if self.organization_id else 'NoOrg'
        return f"{self.name} ({org_label} - {self.visibility})"


class SubscriptionStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    UNSUBSCRIBED = 'UNSUBSCRIBED', 'Unsubscribed'
    PENDING = 'PENDING', 'Pending'


class ChannelSubscription(TimeStampedUUIDModel):
    """
    Recipient subscription to an organization-owned publishing channel.
    Unique per (channel, recipient); unsubscribe preserves history by updating status.
    """
    channel = models.ForeignKey(
        Channel,
        on_delete=models.CASCADE,
        related_name='subscriptions',
        db_index=True,
    )
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.CASCADE,
        related_name='channel_subscriptions',
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=SubscriptionStatus.choices,
        default=SubscriptionStatus.ACTIVE,
        db_index=True,
    )
    subscribed_at = models.DateTimeField(default=timezone.now)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'channel_subscriptions'
        ordering = ['-subscribed_at']
        constraints = [
            models.UniqueConstraint(
                fields=['channel', 'recipient'],
                name='unique_channel_recipient_subscription',
            ),
        ]

    def clean(self):
        super().clean()
        if self.channel_id and self.channel.channel_type != ChannelType.PUBLISHING:
            raise ValidationError('Subscriptions are only allowed for PUBLISHING channels.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.recipient.email} -> {self.channel.name} ({self.status})"


class InvitationStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    ACCEPTED = 'ACCEPTED', 'Accepted'
    DECLINED = 'DECLINED', 'Declined'
    EXPIRED = 'EXPIRED', 'Expired'


class ChannelInvitation(TimeStampedUUIDModel):
    """
    Secure email-based invitation to a PRIVATE organization publishing channel.
    Stores only SHA-256 hash of the invitation token.
    """
    channel = models.ForeignKey(
        Channel,
        on_delete=models.CASCADE,
        related_name='invitations',
        db_index=True,
    )
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='channel_invitations',
    )
    invitee_email = models.EmailField(max_length=255, db_index=True)
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
        db_index=True,
    )
    invited_by_membership = models.ForeignKey(
        OrganizationMembership,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_channel_invitations',
    )
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'channel_invitations'
        ordering = ['-created_at']

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode('utf-8')).hexdigest()

    @classmethod
    def generate_token_pair(cls) -> tuple[str, str]:
        raw = secrets.token_urlsafe(32)
        return raw, cls.hash_token(raw)

    def clean(self):
        super().clean()
        if self.invitee_email:
            self.invitee_email = self.invitee_email.lower().strip()
        if self.channel_id and self.channel.channel_type != ChannelType.PUBLISHING:
            raise ValidationError('Invitations are only allowed for PUBLISHING channels.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"Invite {self.invitee_email} -> {self.channel.name} ({self.status})"
