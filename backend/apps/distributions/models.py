from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from apps.core.models import TimeStampedUUIDModel
from apps.organizations.models import Organization, OrganizationMembership
from apps.campaigns.models import Campaign, CampaignContent
from apps.channels.models import Channel
from apps.audience.models import AudienceRecord
from apps.authentication.models import Recipient


class DistributionJobStatus(models.TextChoices):
    QUEUED = 'QUEUED', 'Queued'
    SCHEDULED = 'SCHEDULED', 'Scheduled'
    PROCESSING = 'PROCESSING', 'Processing'
    COMPLETED = 'COMPLETED', 'Completed'
    PARTIALLY_FAILED = 'PARTIALLY_FAILED', 'Partially Failed'
    FAILED = 'FAILED', 'Failed'
    CANCELLED = 'CANCELLED', 'Cancelled'


class DeliveryStatus(models.TextChoices):
    QUEUED = 'QUEUED', 'Queued'
    SENT = 'SENT', 'Sent'
    DELIVERED = 'DELIVERED', 'Delivered'
    READ = 'READ', 'Read'
    FAILED = 'FAILED', 'Failed'
    BOUNCED = 'BOUNCED', 'Bounced'


class AttemptStatus(models.TextChoices):
    QUEUED = 'QUEUED', 'Queued'
    PROCESSING = 'PROCESSING', 'Processing'
    SENT = 'SENT', 'Sent'
    DELIVERED = 'DELIVERED', 'Delivered'
    FAILED = 'FAILED', 'Failed'
    BOUNCED = 'BOUNCED', 'Bounced'


class ErrorClassification(models.TextChoices):
    NONE = 'NONE', 'None'
    TRANSIENT = 'TRANSIENT', 'Transient'
    PERMANENT = 'PERMANENT', 'Permanent'


class DistributionJob(TimeStampedUUIDModel):
    """
    Represents one campaign execution or scheduled distribution run.
    Preserves historical execution records across re-runs.
    """
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='distribution_jobs',
        db_index=True,
    )
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='distribution_jobs',
        db_index=True,
    )
    created_by_membership = models.ForeignKey(
        OrganizationMembership,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_distribution_jobs',
    )
    channels = models.ManyToManyField(
        Channel,
        related_name='distribution_jobs',
        blank=True,
    )
    status = models.CharField(
        max_length=25,
        choices=DistributionJobStatus.choices,
        default=DistributionJobStatus.QUEUED,
        db_index=True,
    )
    scheduled_at = models.DateTimeField(null=True, blank=True, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    celery_task_id = models.CharField(max_length=255, blank=True, default='')
    idempotency_key = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    simulation_mode = models.CharField(max_length=30, default='NORMAL')
    execution_context = models.JSONField(default=dict, blank=True)

    total_targets = models.PositiveIntegerField(default=0)
    queued_count = models.PositiveIntegerField(default=0)
    sent_count = models.PositiveIntegerField(default=0)
    delivered_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'distribution_jobs'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'idempotency_key'],
                condition=models.Q(idempotency_key__isnull=False),
                name='unique_org_distribution_idempotency_key',
            ),
        ]

    def clean(self):
        super().clean()
        if self.campaign_id and self.organization_id and self.campaign.organization_id != self.organization_id:
            raise ValidationError('DistributionJob campaign must belong to the same organization.')
        if self.created_by_membership_id and self.created_by_membership.organization_id != self.organization_id:
            raise ValidationError('Creator membership must belong to the same organization.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def refresh_counters(self):
        qs = self.delivery_records.all()
        total = qs.count()
        queued = qs.filter(status=DeliveryStatus.QUEUED).count()
        sent = qs.filter(status=DeliveryStatus.SENT).count()
        delivered = qs.filter(status__in=[DeliveryStatus.DELIVERED, DeliveryStatus.READ]).count()
        failed = qs.filter(status__in=[DeliveryStatus.FAILED, DeliveryStatus.BOUNCED]).count()

        self.total_targets = total
        self.queued_count = queued
        self.sent_count = sent
        self.delivered_count = delivered
        self.failed_count = failed

        if self.status != DistributionJobStatus.CANCELLED and queued == 0 and total > 0:
            succeeded = sent + delivered
            if failed == 0:
                self.status = DistributionJobStatus.COMPLETED
            elif succeeded > 0:
                self.status = DistributionJobStatus.PARTIALLY_FAILED
            else:
                self.status = DistributionJobStatus.FAILED
            if not self.completed_at:
                self.completed_at = timezone.now()
        elif self.status != DistributionJobStatus.CANCELLED and total == 0:
            self.status = DistributionJobStatus.COMPLETED
            if not self.completed_at:
                self.completed_at = timezone.now()

        self.save(
            update_fields=[
                'total_targets',
                'queued_count',
                'sent_count',
                'delivered_count',
                'failed_count',
                'status',
                'completed_at',
                'updated_at',
            ]
        )

    def __str__(self):
        return f"Job {str(self.id)[:8]} - {self.campaign.title} ({self.status})"


class DeliveryRecord(TimeStampedUUIDModel):
    """
    One delivery record per recipient-target and channel/medium within a DistributionJob.
    """
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='m3_delivery_records',
        db_index=True,
    )
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='m3_delivery_records',
        db_index=True,
    )
    distribution_job = models.ForeignKey(
        DistributionJob,
        on_delete=models.CASCADE,
        related_name='delivery_records',
        db_index=True,
    )
    channel = models.ForeignKey(
        Channel,
        on_delete=models.PROTECT,
        related_name='delivery_records',
        db_index=True,
    )
    campaign_content = models.ForeignKey(
        CampaignContent,
        on_delete=models.PROTECT,
        related_name='m3_delivery_records',
    )
    audience_record = models.ForeignKey(
        AudienceRecord,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='m3_delivery_records',
    )
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='m3_delivery_records',
    )
    delivered_language = models.CharField(max_length=20, default='en')
    rendered_subject = models.CharField(max_length=500, blank=True, default='')
    rendered_body = models.TextField(blank=True, default='')
    status = models.CharField(
        max_length=20,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.QUEUED,
        db_index=True,
    )
    attempt_count = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=3)
    provider_reference = models.CharField(max_length=255, blank=True, default='', db_index=True)
    error_code = models.CharField(max_length=100, blank=True, default='')
    error_message = models.TextField(blank=True, default='')

    queued_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'delivery_records'
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        if not self.audience_record_id and not self.recipient_id:
            raise ValidationError('At least one of audience_record or recipient must be provided.')
        if self.audience_record_id and self.audience_record.organization_id != self.organization_id:
            raise ValidationError('AudienceRecord must belong to the same organization as the DeliveryRecord.')
        if (
            self.audience_record_id
            and self.recipient_id
            and self.audience_record.recipient_id
            and self.audience_record.recipient_id != self.recipient_id
        ):
            raise ValidationError('AudienceRecord and Recipient must resolve to the same linked person.')
        if self.campaign_id and self.campaign.organization_id != self.organization_id:
            raise ValidationError('Campaign must belong to the same organization.')
        if self.distribution_job_id and self.distribution_job.organization_id != self.organization_id:
            raise ValidationError('DistributionJob must belong to the same organization.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        target = self.recipient.email if self.recipient_id else (self.audience_record.email if self.audience_record_id else 'Target')
        return f"{target} via {self.channel.name} [{self.status}]"


class DeliveryAttempt(TimeStampedUUIDModel):
    """
    Records an individual execution attempt for a DeliveryRecord (retries create new attempts).
    """
    delivery_record = models.ForeignKey(
        DeliveryRecord,
        on_delete=models.CASCADE,
        related_name='attempts',
        db_index=True,
    )
    attempt_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=AttemptStatus.choices,
        default=AttemptStatus.PROCESSING,
    )
    provider_reference = models.CharField(max_length=255, blank=True, default='', db_index=True)
    error_classification = models.CharField(
        max_length=20,
        choices=ErrorClassification.choices,
        default=ErrorClassification.NONE,
    )
    error_message = models.TextField(blank=True, default='')
    retry_eligible = models.BooleanField(default=False)
    next_retry_at = models.DateTimeField(null=True, blank=True)
    attempted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'delivery_attempts'
        ordering = ['attempt_number']
        constraints = [
            models.UniqueConstraint(
                fields=['delivery_record', 'attempt_number'],
                name='unique_delivery_record_attempt_number',
            ),
        ]

    def __str__(self):
        return f"Attempt #{self.attempt_number} for {self.delivery_record_id} [{self.status}]"


class PushSubscription(TimeStampedUUIDModel):
    """
    Browser Web Push (VAPID) subscription bound strictly to an authenticated Recipient.
    """
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.CASCADE,
        related_name='push_subscriptions',
        db_index=True,
    )
    endpoint = models.URLField(max_length=1000)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    user_agent = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    deactivated_at = models.DateTimeField(null=True, blank=True)
    deactivation_reason = models.CharField(max_length=100, blank=True, default='')

    class Meta:
        db_table = 'push_subscriptions'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['endpoint'],
                condition=models.Q(is_active=True),
                name='unique_active_push_subscription_endpoint',
            ),
        ]

    def __str__(self):
        state = 'active' if self.is_active else 'inactive'
        return f"PushSubscription({self.recipient_id}, {state})"
