import uuid
from django.db import models
from django.core.exceptions import ValidationError
from apps.organizations.models import Organization
from apps.authentication.models import StaffUser
from apps.campaigns.models import CampaignType
from apps.templates.placeholders import extract_placeholders, validate_template_placeholders


class CommunicationTemplate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='templates'
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    category = models.CharField(
        max_length=50,
        choices=CampaignType.choices,
        default=CampaignType.AWARENESS
    )
    channel_types = models.JSONField(default=list, blank=True)
    language = models.CharField(max_length=50, default='English')
    subject = models.CharField(max_length=255, blank=True, default='')
    body_template = models.TextField()
    placeholders = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        StaffUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_templates'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'communication_templates'
        unique_together = ('organization', 'name')
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        combined_text = f"{self.subject} {self.body_template}"
        invalid = validate_template_placeholders(combined_text)
        if invalid:
            raise ValidationError({
                'body_template': f"Unsupported or malformed placeholders: {', '.join(invalid)}"
            })
        self.placeholders = extract_placeholders(combined_text)

    def save(self, *args, **kwargs):
        combined_text = f"{self.subject} {self.body_template}"
        self.placeholders = extract_placeholders(combined_text)
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.category} / {self.language}) - {self.organization.name}"

