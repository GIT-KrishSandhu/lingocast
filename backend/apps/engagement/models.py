import hashlib
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from apps.core.models import TimeStampedUUIDModel
from apps.organizations.models import Organization
from apps.campaigns.models import Campaign, CampaignDeliveryRecord
from apps.channels.models import Channel
from apps.distributions.models import DeliveryRecord
from apps.audience.models import AudienceRecord
from apps.authentication.models import Recipient


class EngagementEventType(models.TextChoices):
    OPEN = 'OPEN', 'Open'
    CLICK = 'CLICK', 'Click'
    RESPONSE = 'RESPONSE', 'Response'
    PARTICIPATION = 'PARTICIPATION', 'Participation'
    VIEW = 'VIEW', 'View'


class FeedbackCategory(models.TextChoices):
    GENERAL = 'GENERAL', 'General'
    QUESTION = 'QUESTION', 'Question'
    COMPLAINT = 'COMPLAINT', 'Complaint'
    SUGGESTION = 'SUGGESTION', 'Suggestion'


class FeedbackAnalysisStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    PROCESSING = 'PROCESSING', 'Processing'
    COMPLETED = 'COMPLETED', 'Completed'
    FAILED = 'FAILED', 'Failed'
    SKIPPED = 'SKIPPED', 'Skipped'


class FeedbackSentiment(models.TextChoices):
    POSITIVE = 'POSITIVE', 'Positive'
    NEUTRAL = 'NEUTRAL', 'Neutral'
    NEGATIVE = 'NEGATIVE', 'Negative'


def compute_feedback_content_hash(comment: str, language: str = 'en') -> str:
    normalized = f"{(language or 'en').strip().lower()}::{(comment or '').strip()}"
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def _resolve_delivery_recipient_id(delivery_obj) -> str | None:
    if delivery_obj is None:
        return None
    if delivery_obj.recipient_id:
        return str(delivery_obj.recipient_id)
    if delivery_obj.audience_record_id and delivery_obj.audience_record.recipient_id:
        return str(delivery_obj.audience_record.recipient_id)
    return None


class EngagementEvent(TimeStampedUUIDModel):
    """
    Records an observed recipient engagement interaction (OPEN, CLICK, RESPONSE,
    PARTICIPATION, VIEW) tied to a campaign and optional delivery context.
    """
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='engagement_events',
        db_index=True,
    )
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='engagement_events',
        db_index=True,
    )
    delivery_record = models.ForeignKey(
        DeliveryRecord,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='engagement_events',
        db_index=True,
    )
    legacy_delivery_record = models.ForeignKey(
        CampaignDeliveryRecord,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='engagement_events',
        db_index=True,
    )
    channel = models.ForeignKey(
        Channel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='engagement_events',
    )
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='engagement_events',
        db_index=True,
    )
    audience_record = models.ForeignKey(
        AudienceRecord,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='engagement_events',
    )
    event_type = models.CharField(
        max_length=20,
        choices=EngagementEventType.choices,
        db_index=True,
    )
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)
    dedup_key = models.CharField(max_length=128, null=True, blank=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'engagement_events'
        ordering = ['-occurred_at', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['recipient', 'dedup_key'],
                condition=models.Q(recipient__isnull=False, dedup_key__isnull=False),
                name='unique_recipient_engagement_dedup_key',
            ),
        ]

    def clean(self):
        super().clean()
        if self.delivery_record_id and self.legacy_delivery_record_id:
            raise ValidationError('Cannot reference both delivery_record and legacy_delivery_record.')

        if self.campaign_id and self.organization_id and self.campaign.organization_id != self.organization_id:
            raise ValidationError('Campaign must belong to the same organization as the EngagementEvent.')

        if self.delivery_record_id:
            if self.delivery_record.organization_id != self.organization_id:
                raise ValidationError('DeliveryRecord must belong to the same organization.')
            if self.delivery_record.campaign_id != self.campaign_id:
                raise ValidationError('DeliveryRecord must belong to the same campaign.')
            resolved_rid = _resolve_delivery_recipient_id(self.delivery_record)
            if self.recipient_id and resolved_rid and resolved_rid != str(self.recipient_id):
                raise ValidationError('Recipient does not own the referenced DeliveryRecord.')

        if self.legacy_delivery_record_id:
            if self.legacy_delivery_record.organization_id != self.organization_id:
                raise ValidationError('CampaignDeliveryRecord must belong to the same organization.')
            if self.legacy_delivery_record.campaign_id != self.campaign_id:
                raise ValidationError('CampaignDeliveryRecord must belong to the same campaign.')
            resolved_rid = _resolve_delivery_recipient_id(self.legacy_delivery_record)
            if self.recipient_id and resolved_rid and resolved_rid != str(self.recipient_id):
                raise ValidationError('Recipient does not own the referenced CampaignDeliveryRecord.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.event_type} on {self.campaign.title} ({self.occurred_at})"


class RecipientFeedback(TimeStampedUUIDModel):
    """
    Recipient-submitted feedback tied to a campaign and optional delivery record.
    """
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='recipient_feedbacks',
        db_index=True,
    )
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='recipient_feedbacks',
        db_index=True,
    )
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.CASCADE,
        related_name='feedback_submissions',
        db_index=True,
    )
    delivery_record = models.ForeignKey(
        DeliveryRecord,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feedback_submissions',
    )
    legacy_delivery_record = models.ForeignKey(
        CampaignDeliveryRecord,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feedback_submissions',
    )
    category = models.CharField(
        max_length=20,
        choices=FeedbackCategory.choices,
        default=FeedbackCategory.GENERAL,
        db_index=True,
    )
    comment = models.TextField(blank=True, default='')
    language = models.CharField(max_length=20, default='en')
    client_submission_id = models.CharField(max_length=128, null=True, blank=True)

    class Meta:
        db_table = 'recipient_feedback'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['recipient', 'client_submission_id'],
                condition=models.Q(client_submission_id__isnull=False),
                name='unique_recipient_feedback_client_submission_id',
            ),
        ]

    def clean(self):
        super().clean()
        if self.delivery_record_id and self.legacy_delivery_record_id:
            raise ValidationError('Cannot reference both delivery_record and legacy_delivery_record.')

        if len(self.comment or '') > 2000:
            raise ValidationError('Feedback comment cannot exceed 2000 characters.')

        if self.campaign_id and self.organization_id and self.campaign.organization_id != self.organization_id:
            raise ValidationError('Campaign must belong to the same organization as the feedback.')

        if self.delivery_record_id:
            if self.delivery_record.organization_id != self.organization_id:
                raise ValidationError('DeliveryRecord must belong to the same organization.')
            if self.delivery_record.campaign_id != self.campaign_id:
                raise ValidationError('DeliveryRecord must belong to the same campaign.')
            resolved_rid = _resolve_delivery_recipient_id(self.delivery_record)
            if resolved_rid and resolved_rid != str(self.recipient_id):
                raise ValidationError('Recipient does not own the referenced DeliveryRecord.')

        if self.legacy_delivery_record_id:
            if self.legacy_delivery_record.organization_id != self.organization_id:
                raise ValidationError('CampaignDeliveryRecord must belong to the same organization.')
            if self.legacy_delivery_record.campaign_id != self.campaign_id:
                raise ValidationError('CampaignDeliveryRecord must belong to the same campaign.')
            resolved_rid = _resolve_delivery_recipient_id(self.legacy_delivery_record)
            if resolved_rid and resolved_rid != str(self.recipient_id):
                raise ValidationError('Recipient does not own the referenced CampaignDeliveryRecord.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.category} feedback by {self.recipient.email} on {self.campaign.title}"


class FeedbackAnalysis(TimeStampedUUIDModel):
    """
    Asynchronous AI sentiment analysis record associated with a RecipientFeedback.
    """
    feedback = models.OneToOneField(
        RecipientFeedback,
        on_delete=models.CASCADE,
        related_name='analysis',
    )
    status = models.CharField(
        max_length=20,
        choices=FeedbackAnalysisStatus.choices,
        default=FeedbackAnalysisStatus.PENDING,
        db_index=True,
    )
    sentiment_label = models.CharField(
        max_length=20,
        choices=FeedbackSentiment.choices,
        null=True,
        blank=True,
        db_index=True,
    )
    sentiment_score = models.FloatField(null=True, blank=True)
    detected_tone = models.CharField(max_length=100, blank=True, default='')
    urgency_level = models.CharField(max_length=30, blank=True, default='')
    content_hash = models.CharField(max_length=64, blank=True, default='', db_index=True)
    raw_response = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True, default='')
    attempt_count = models.PositiveIntegerField(default=0)
    analyzed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'feedback_analyses'
        ordering = ['-created_at']

    def __str__(self):
        return f"Analysis for {self.feedback_id} [{self.status}: {self.sentiment_label}]"
