"""
Onboarding request, software, approval, and usage models.
"""
from django.db import models
from django.conf import settings
from django.utils import timezone


class RequestStatus(models.TextChoices):
    CREATED = 'CREATED', 'Created'
    PENDING_HOD_APPROVAL = 'PENDING_HOD_APPROVAL', 'Pending HOD Approval'
    APPROVED = 'APPROVED', 'Approved'
    PENDING_INSTALL = 'PENDING_INSTALL', 'Pending Install'
    COMPLETED = 'COMPLETED', 'Completed'
    REJECTED = 'REJECTED', 'Rejected'


class SoftwareRequestStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    INSTALLED = 'INSTALLED', 'Installed'
    REJECTED = 'REJECTED', 'Rejected'


class LicenseType(models.TextChoices):
    FREEWARE = 'FREEWARE', 'Freeware'
    OPEN_SOURCE = 'OPEN_SOURCE', 'Open Source'
    COMMERCIAL = 'COMMERCIAL', 'Commercial'
    ENTERPRISE = 'ENTERPRISE', 'Enterprise'


class SoftwareCatalog(models.Model):
    """
    Master list of software that can be requested.
    Managed by IT Admin.
    """
    name = models.CharField(max_length=200, unique=True)
    category = models.CharField(max_length=100)
    vendor = models.CharField(max_length=200, blank=True)
    license_type = models.CharField(
        max_length=20,
        choices=LicenseType.choices,
        default=LicenseType.FREEWARE,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'software_catalog'
        ordering = ['category', 'name']

    def __str__(self):
        return f'{self.name} ({self.category})'


class OnboardingRequest(models.Model):
    """
    Represents a single employee's onboarding request lifecycle.
    One request per user (enforced at serializer level).
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='onboarding_request',
    )
    status = models.CharField(
        max_length=30,
        choices=RequestStatus.choices,
        default=RequestStatus.CREATED,
        db_index=True,
    )
    created_at = models.DateTimeField(default=timezone.now)
    hod_approval_date = models.DateTimeField(null=True, blank=True)
    completed_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'onboarding_requests'
        ordering = ['-created_at']

    def __str__(self):
        return f'Request #{self.pk} — {self.user.name} [{self.status}]'


class SoftwareRequest(models.Model):
    """
    Individual software item within an onboarding request.
    """
    request = models.ForeignKey(
        OnboardingRequest,
        on_delete=models.CASCADE,
        related_name='software_requests',
    )
    software = models.ForeignKey(
        SoftwareCatalog,
        on_delete=models.PROTECT,
        related_name='software_requests',
        null=True,
        blank=True,
    )
    # Denormalised name for history (in case catalog entry is renamed)
    software_name = models.CharField(max_length=200)
    category = models.CharField(max_length=100, blank=True)
    license_type = models.CharField(max_length=20, blank=True)
    status = models.CharField(
        max_length=20,
        choices=SoftwareRequestStatus.choices,
        default=SoftwareRequestStatus.PENDING,
        db_index=True,
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'software_requests'
        ordering = ['software_name']

    def __str__(self):
        return f'{self.software_name} [{self.status}]'


class Approval(models.Model):
    """
    Approval/rejection action recorded for each workflow step.
    """
    request = models.ForeignKey(
        OnboardingRequest,
        on_delete=models.CASCADE,
        related_name='approvals',
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='approvals_given',
    )
    role = models.CharField(max_length=20)
    action = models.CharField(max_length=20)   # APPROVED | REJECTED | COMPLETED
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'approvals'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} by {self.approver} on request #{self.request_id}'


class SoftwareUsage(models.Model):
    """
    Tracks which users have been assigned which software.
    Used for the analytics dashboard.
    """
    software = models.ForeignKey(
        SoftwareCatalog,
        on_delete=models.CASCADE,
        related_name='usages',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='software_usages',
    )
    assigned_date = models.DateTimeField(default=timezone.now)
    unassigned_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'software_usage'
        ordering = ['-assigned_date']

    def __str__(self):
        return f'{self.software.name} → {self.user.name}'
