from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.contrib.auth.hashers import make_password, check_password as django_check_password
from apps.core.models import TimeStampedUUIDModel

class StaffUserManager(BaseUserManager):
    def create_user(self, email, password=None, full_name='', **extra_fields):
        if not email:
            raise ValueError('Staff email must be provided')
        email = self.normalize_email(email).lower()
        user = self.model(email=email, full_name=full_name, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, full_name='Super Admin', **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(email, password, full_name, **extra_fields)

class StaffUser(AbstractBaseUser, PermissionsMixin, TimeStampedUUIDModel):
    email = models.EmailField(unique=True, max_length=255, db_index=True)
    full_name = models.CharField(max_length=255)
    preferred_language = models.CharField(max_length=50, default='en')
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = StaffUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        verbose_name = 'Staff User'
        verbose_name_plural = 'Staff Users'
        ordering = ['email']

    @property
    def actor_type(self):
        return 'staff'

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.lower().strip()

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

class Recipient(TimeStampedUUIDModel):
    """
    Global platform identity for registered recipients across all organizations.
    """
    email = models.EmailField(unique=True, max_length=255, db_index=True)
    password = models.CharField(max_length=255)
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=50, blank=True, default='')
    preferred_language = models.CharField(max_length=50, default='English')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Registered Recipient'
        verbose_name_plural = 'Registered Recipients'
        ordering = ['email']

    @property
    def actor_type(self):
        return 'recipient'

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        return django_check_password(raw_password, self.password)

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.lower().strip()

    def __str__(self):
        return f"{self.full_name} <{self.email}> ({self.preferred_language})"

