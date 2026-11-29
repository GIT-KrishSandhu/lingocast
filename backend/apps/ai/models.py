import uuid
from django.db import models
from django.core.exceptions import ValidationError
from apps.organizations.models import Organization, OrganizationMembership
from apps.campaigns.models import Campaign, CampaignContent


class AITaskType(models.TextChoices):
    CONTENT_GENERATION = 'CONTENT_GENERATION', 'Campaign Content Generation'
    TRANSLATION = 'TRANSLATION', 'Multilingual Translation'
    PERSONALIZATION = 'PERSONALIZATION', 'Audience Demographic Personalization'
    COMPLIANCE_VALIDATION = 'COMPLIANCE_VALIDATION', 'Content Quality & Compliance Validation'


class AITaskStatus(models.TextChoices):
    QUEUED = 'QUEUED', 'Queued'
    PROCESSING = 'PROCESSING', 'Processing'
    COMPLETED = 'COMPLETED', 'Completed'
    FAILED = 'FAILED', 'Failed'


class AITask(models.Model):
    """
    Lifecycle model for asynchronous AI generation and translation operations.
    Owned exclusively by Django. Created before task dispatch to Celery.
    Results are persisted back to CampaignContent through Django ORM.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='ai_tasks'
    )
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='ai_tasks'
    )
    campaign_content = models.ForeignKey(
        CampaignContent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_tasks'
    )
    created_by_membership = models.ForeignKey(
        OrganizationMembership,
        on_delete=models.PROTECT,
        related_name='ai_tasks'
    )
    task_type = models.CharField(
        max_length=50,
        choices=AITaskType.choices,
        default=AITaskType.CONTENT_GENERATION
    )
    status = models.CharField(
        max_length=50,
        choices=AITaskStatus.choices,
        default=AITaskStatus.QUEUED
    )
    idempotency_key = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        db_index=True
    )
    celery_task_id = models.CharField(
        max_length=255,
        blank=True,
        default=''
    )
    input_parameters = models.JSONField(
        default=dict,
        blank=True,
        help_text="Snapshot of parameters passed to the AI microservice"
    )
    result_metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Metadata returned from AI microservice (model, latency, tokens, billable chars)"
    )
    error_detail = models.TextField(
        blank=True,
        default='',
        help_text="Sanitized, human-readable error description if task failed"
    )
    retry_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of retry attempts executed"
    )
    max_retries = models.PositiveIntegerField(
        default=3,
        help_text="Maximum allowed retries on transient errors"
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ai_tasks'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['campaign', 'status']),
            models.Index(fields=['organization', 'idempotency_key']),
        ]

    def clean(self):
        super().clean()
        if self.campaign_id and self.campaign.organization_id != self.organization_id:
            raise ValidationError({'campaign': 'Campaign must belong to the active organization.'})
        if self.created_by_membership_id and self.created_by_membership.organization_id != self.organization_id:
            raise ValidationError({'created_by_membership': 'Requester membership must belong to the active organization.'})
        if self.campaign_content_id and self.campaign_content.campaign_id != self.campaign_id:
            raise ValidationError({'campaign_content': 'CampaignContent must belong to the assigned campaign.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"AITask [{self.task_type}] {self.status} (ID: {self.id})"

