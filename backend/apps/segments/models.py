from django.db import models
from apps.core.models import TimeStampedUUIDModel
from apps.organizations.models import Organization
from apps.authentication.models import StaffUser

class AudienceSegment(TimeStampedUUIDModel):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='segments',
        db_index=True
    )
    created_by = models.ForeignKey(
        StaffUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_segments'
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    criteria = models.JSONField(
        default=dict,
        help_text='JSON criteria containing operator (AND/OR) and rule conditions.'
    )

    class Meta:
        verbose_name = 'Audience Segment'
        verbose_name_plural = 'Audience Segments'
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'name'],
                name='unique_org_segment_name'
            )
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.organization.name})"

