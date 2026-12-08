"""
Custom User model for IT Onboarding Portal.
Extends AbstractBaseUser to store role, department, and HOD reference.
"""
import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserRole(models.TextChoices):
    IT_ADMIN = 'IT_ADMIN', 'IT Admin'
    HOD = 'HOD', 'Head of Department'
    IT_HELP = 'IT_HELP', 'IT Help'
    END_USER = 'END_USER', 'End User'


class PlantChoice(models.TextChoices):
    HO = 'HO', 'HO'
    P1 = 'P1', 'P1'
    P2 = 'P2', 'P2'
    P3 = 'P3', 'P3'
    P4 = 'P4', 'P4'
    P5 = 'P5', 'P5'


class UserManager(BaseUserManager):
    """Custom manager that uses email as the unique identifier."""

    def create_user(self, email, emp_id, name, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        if not emp_id:
            raise ValueError('Employee ID is required')

        email = self.normalize_email(email)
        extra_fields.setdefault('role', UserRole.END_USER)
        extra_fields.setdefault('is_active', True)

        user = self.model(email=email, emp_id=emp_id, name=name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, emp_id, name, password=None, **extra_fields):
        extra_fields.setdefault('role', UserRole.IT_ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, emp_id, name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model with employee ID, role, department, and HOD linkage.
    Soft-delete is implemented via is_active=False (never physically deleted).
    """
    emp_id = models.CharField(max_length=20, unique=True, db_index=True)
    email = models.EmailField(unique=True, db_index=True)
    name = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.END_USER)
    department = models.CharField(max_length=100, blank=True, default='')
    plant = models.CharField(
        max_length=10,
        choices=PlantChoice.choices,
        default=PlantChoice.HO,
        blank=True,
    )
    hod = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='subordinates',
        help_text='Head of Department for this user',
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)  # Django admin access
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['emp_id', 'name']

    class Meta:
        db_table = 'users'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['role']),
            models.Index(fields=['department']),
        ]

    def __str__(self):
        return f'{self.name} ({self.emp_id}) — {self.role}'

    def soft_delete(self):
        """Mark user as inactive without removing from DB."""
        self.is_active = False
        self.save(update_fields=['is_active', 'updated_at'])


class OTPToken(models.Model):
    """
    Store temporary OTP tokens sent via email for password resets/changes.
    """
    email = models.EmailField(db_index=True)
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(default=timezone.now)
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = 'otp_tokens'
        ordering = ['-created_at']

    def is_valid(self):
        from datetime import timedelta
        return (timezone.now() - self.created_at) < timedelta(minutes=10) and not self.is_used

