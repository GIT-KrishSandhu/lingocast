from django.db import models
from django.utils.text import slugify
from apps.core.models import TimeStampedUUIDModel

class OrganizationStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    INACTIVE = 'INACTIVE', 'Inactive'

class StaffRole(models.TextChoices):
    ORG_ADMIN = 'ORG_ADMIN', 'Organization Administrator'
    CAMPAIGN_MANAGER = 'CAMPAIGN_MANAGER', 'Campaign Manager'
    COMMUNICATION_SPECIALIST = 'COMMUNICATION_SPECIALIST', 'Communication Specialist'

class MembershipStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    INACTIVE = 'INACTIVE', 'Inactive'
    SUSPENDED = 'SUSPENDED', 'Suspended'

class Organization(TimeStampedUUIDModel):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=OrganizationStatus.choices,
        default=OrganizationStatus.ACTIVE,
        db_index=True
    )

    class Meta:
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class OrganizationMembership(TimeStampedUUIDModel):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='memberships',
        db_index=True
    )
    staff_user = models.ForeignKey(
        'authentication.StaffUser',
        on_delete=models.CASCADE,
        related_name='memberships',
        db_index=True
    )
    role = models.CharField(
        max_length=30,
        choices=StaffRole.choices,
        default=StaffRole.CAMPAIGN_MANAGER,
        db_index=True
    )
    status = models.CharField(
        max_length=20,
        choices=MembershipStatus.choices,
        default=MembershipStatus.ACTIVE,
        db_index=True
    )

    class Meta:
        verbose_name = 'Organization Membership'
        verbose_name_plural = 'Organization Memberships'
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'staff_user'],
                name='unique_organization_staff_membership'
            )
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.staff_user.email} - {self.organization.name} ({self.role})"

