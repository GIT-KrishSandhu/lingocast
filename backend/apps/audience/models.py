from django.db import models
from apps.core.models import TimeStampedUUIDModel
from apps.organizations.models import Organization
from apps.authentication.models import Recipient

class AudienceRecord(TimeStampedUUIDModel):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='audience_records',
        db_index=True
    )
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audience_records',
        db_index=True
    )
    full_name = models.CharField(max_length=255)
    email = models.EmailField(max_length=255, db_index=True)
    phone = models.CharField(max_length=50, blank=True, default='')
    age = models.PositiveIntegerField(null=True, blank=True)
    gender = models.CharField(max_length=20, blank=True, default='')
    occupation = models.CharField(max_length=100, blank=True, default='')
    preferred_language = models.CharField(max_length=50, default='English', db_index=True)
    state = models.CharField(max_length=100, blank=True, default='', db_index=True)
    district = models.CharField(max_length=100, blank=True, default='', db_index=True)
    city = models.CharField(max_length=100, blank=True, default='', db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        verbose_name = 'Audience Record'
        verbose_name_plural = 'Audience Records'
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'email'],
                name='unique_org_audience_email'
            ),
            models.UniqueConstraint(
                fields=['organization', 'recipient'],
                condition=models.Q(recipient__isnull=False),
                name='unique_org_recipient_audience_record'
            ),
        ]
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.lower().strip()

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower().strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} <{self.email}> ({self.organization.name})"

