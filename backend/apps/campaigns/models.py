import uuid
from django.db import models
from django.core.exceptions import ValidationError
from apps.organizations.models import Organization, OrganizationMembership
from apps.segments.models import AudienceSegment


class CampaignType(models.TextChoices):
    AWARENESS = 'AWARENESS', 'Public Awareness Drive'
    EMERGENCY = 'EMERGENCY', 'Emergency Alert'
    EDUCATIONAL = 'EDUCATIONAL', 'Educational Notification'
    ORGANIZATIONAL = 'ORGANIZATIONAL', 'Organizational Announcement'


class CampaignStatus(models.TextChoices):
    DRAFT = 'DRAFT', 'Draft'
    IN_REVIEW = 'IN_REVIEW', 'In Review'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'
    SCHEDULED = 'SCHEDULED', 'Scheduled'
    RUNNING = 'RUNNING', 'Running'
    COMPLETED = 'COMPLETED', 'Completed'
    CANCELLED = 'CANCELLED', 'Cancelled'


class Campaign(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='campaigns'
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    campaign_type = models.CharField(
        max_length=50,
        choices=CampaignType.choices,
        default=CampaignType.AWARENESS
    )
    objectives = models.TextField(blank=True, default='')
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=CampaignStatus.choices,
        default=CampaignStatus.DRAFT
    )
    created_by_membership = models.ForeignKey(
        OrganizationMembership,
        on_delete=models.PROTECT,
        related_name='created_campaigns'
    )
    approved_by_membership = models.ForeignKey(
        OrganizationMembership,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_campaigns'
    )
    rejection_reason = models.TextField(blank=True, default='')
    reviewed_at = models.DateTimeField(null=True, blank=True)

    segments = models.ManyToManyField(
        AudienceSegment,
        through='CampaignSegment',
        related_name='campaigns',
        blank=True
    )
    assigned_memberships = models.ManyToManyField(
        OrganizationMembership,
        through='CampaignAssignment',
        related_name='assigned_campaigns',
        blank=True
    )
    selected_templates = models.ManyToManyField(
        'communication_templates.CommunicationTemplate',
        through='CampaignTemplate',
        related_name='campaigns_selected',
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'campaigns'
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        if self.starts_at and self.ends_at and self.ends_at < self.starts_at:
            raise ValidationError({'ends_at': 'End date and time cannot be earlier than start date and time.'})
        if self.created_by_membership_id and self.created_by_membership.organization_id != self.organization_id:
            raise ValidationError({'created_by_membership': 'Creator membership must belong to the campaign organization.'})
        if self.approved_by_membership_id and self.approved_by_membership.organization_id != self.organization_id:
            raise ValidationError({'approved_by_membership': 'Approver membership must belong to the campaign organization.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.status}) - {self.organization.name}"


class CampaignSegment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='campaign_segments'
    )
    segment = models.ForeignKey(
        AudienceSegment,
        on_delete=models.CASCADE,
        related_name='segment_campaigns'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'campaign_segments'
        unique_together = ('campaign', 'segment')

    def clean(self):
        super().clean()
        if self.campaign_id and self.segment_id:
            if self.campaign.organization_id != self.segment.organization_id:
                raise ValidationError('Campaign and AudienceSegment must belong to the same organization.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class CampaignAssignment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    membership = models.ForeignKey(
        OrganizationMembership,
        on_delete=models.CASCADE,
        related_name='campaign_assignments'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'campaign_assignments'
        unique_together = ('campaign', 'membership')

    def clean(self):
        super().clean()
        if self.campaign_id and self.membership_id:
            if self.campaign.organization_id != self.membership.organization_id:
                raise ValidationError('Campaign and staff membership must belong to the same organization.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class CampaignTemplate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='campaign_templates'
    )
    template = models.ForeignKey(
        'communication_templates.CommunicationTemplate',
        on_delete=models.CASCADE,
        related_name='template_campaigns'
    )
    selected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'campaign_templates'
        unique_together = ('campaign', 'template')

    def clean(self):
        super().clean()
        if self.campaign_id and self.template_id:
            if self.campaign.organization_id != self.template.organization_id:
                raise ValidationError('Campaign and CommunicationTemplate must belong to the same organization.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class CampaignContent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='contents'
    )
    language = models.CharField(max_length=50, default='English')
    subject = models.CharField(max_length=255, blank=True, default='')
    content = models.TextField()
    content_status = models.CharField(max_length=50, default='DRAFT')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'campaign_contents'
        ordering = ['created_at']

    def __str__(self):
        return f"Content ({self.language}) for {self.campaign.title}"

