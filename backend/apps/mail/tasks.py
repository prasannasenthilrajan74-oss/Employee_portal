"""
Celery async mail tasks for all email notification triggers.
Uses MailHog (localhost:1025) in development.
"""
import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()


def _get_user(user_id):
    try:
        return User.objects.get(pk=user_id)
    except User.DoesNotExist:
        logger.error('send_mail task: User %s not found.', user_id)
        return None


# ─── Trigger 1: User created → Welcome email ──────────────────────────────────

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_welcome_email(self, user_id: int, plaintext_password: str):
    """
    Sent by IT Admin after creating a new employee account.
    Contains emp_id and initial password.
    """
    user = _get_user(user_id)
    if not user:
        return

    subject = f'Welcome to the IT Onboarding Portal, {user.name}!'
    body = f"""
Dear {user.name},

Your IT Onboarding Portal account has been created.

Login Credentials:
  Employee ID : {user.emp_id}
  Email       : {user.email}
  Password    : {plaintext_password}

Please log in at http://localhost:5173 and change your password immediately.

Regards,
IT Team
"""
    try:
        send_mail(
            subject=subject,
            message=body.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        logger.info('Welcome email sent to %s (%s).', user.email, user.emp_id)
    except Exception as exc:
        logger.error('Welcome email failed for %s: %s', user.emp_id, exc)
        raise self.retry(exc=exc)


# ─── Trigger 2: Software form submitted → HOD approval email ──────────────────

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_hod_approval_request(self, request_id: int):
    """
    Sent to the employee's HOD when they submit their software request form.
    """
    from apps.onboarding.models import OnboardingRequest  # avoid circular import

    try:
        req = OnboardingRequest.objects.select_related('user', 'user__hod').get(pk=request_id)
    except OnboardingRequest.DoesNotExist:
        logger.error('send_hod_approval_request: Request %s not found.', request_id)
        return

    hod = req.user.hod
    if not hod:
        logger.warning('Request %s has no HOD assigned. Skipping approval email.', request_id)
        return

    software_list = req.software_requests.all()
    software_lines = '\n'.join(
        f'  - {sr.software_name} ({sr.category})' for sr in software_list
    )

    subject = f'[Action Required] Software Approval for {req.user.name}'
    body = f"""
Dear {hod.name},

{req.user.name} ({req.user.emp_id}) from {req.user.department} ({req.user.plant}) has submitted an onboarding 
software request and requires your approval.

Requested Software:
{software_lines}

Please log in to the portal to approve or reject this request:
  http://localhost:5173/dashboard

Request ID: #{request_id}

Regards,
IT Onboarding System
"""
    try:
        send_mail(
            subject=subject,
            message=body.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[hod.email],
            fail_silently=False,
        )
        logger.info('HOD approval email sent to %s for request #%s.', hod.email, request_id)
    except Exception as exc:
        logger.error('HOD approval email failed for request #%s: %s', request_id, exc)
        raise self.retry(exc=exc)


# ─── Trigger 3: HOD approved → IT Help installation task list ─────────────────

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_ithelp_task_list(self, request_id: int):
    """
    Sent to all IT_HELP users after HOD approves a request.
    """
    from apps.onboarding.models import OnboardingRequest
    from apps.users.models import UserRole

    try:
        req = OnboardingRequest.objects.select_related('user').get(pk=request_id)
    except OnboardingRequest.DoesNotExist:
        logger.error('send_ithelp_task_list: Request %s not found.', request_id)
        return

    it_help_users = User.objects.filter(role=UserRole.IT_HELP, is_active=True)
    recipients = list(it_help_users.values_list('email', flat=True))
    if not recipients:
        logger.warning('No IT Help users found to notify for request #%s.', request_id)
        return

    software_list = req.software_requests.all()
    software_lines = '\n'.join(
        f'  - {sr.software_name} ({sr.category}) — License: {sr.license_type}'
        for sr in software_list
    )

    subject = f'[Installation Task] Setup required for {req.user.name}'
    body = f"""
Dear IT Help Team,

The following onboarding request has been approved by the HOD and is ready for installation.

Employee  : {req.user.name} ({req.user.emp_id})
Department: {req.user.department} ({req.user.plant})
Request ID: #{request_id}

Software to Install:
{software_lines}

Please log in to complete this installation:
  http://localhost:5173/dashboard

Regards,
IT Onboarding System
"""
    try:
        send_mail(
            subject=subject,
            message=body.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipients,
            fail_silently=False,
        )
        logger.info('IT Help task email sent for request #%s to %d recipients.', request_id, len(recipients))
    except Exception as exc:
        logger.error('IT Help task email failed for request #%s: %s', request_id, exc)
        raise self.retry(exc=exc)


# ─── Trigger 4: Installation complete → User notification ─────────────────────

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_completion_email(self, request_id: int):
    """
    Sent to the employee after IT Help marks their setup as complete.
    """
    from apps.onboarding.models import OnboardingRequest

    try:
        req = OnboardingRequest.objects.select_related('user').get(pk=request_id)
    except OnboardingRequest.DoesNotExist:
        logger.error('send_completion_email: Request %s not found.', request_id)
        return

    installed = req.software_requests.filter(status='INSTALLED')
    software_lines = '\n'.join(f'  ✓ {sr.software_name}' for sr in installed)

    subject = f'Your IT Setup is Ready, {req.user.name}!'
    body = f"""
Dear {req.user.name},

Your IT onboarding setup has been completed. The following software has been installed 
on your workstation:

{software_lines}

If you have any issues, please raise a ticket with the IT Help team.

Welcome aboard!

Regards,
IT Team
"""
    try:
        send_mail(
            subject=subject,
            message=body.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[req.user.email],
            fail_silently=False,
        )
        logger.info('Completion email sent to %s for request #%s.', req.user.email, request_id)
    except Exception as exc:
        logger.error('Completion email failed for request #%s: %s', request_id, exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_otp_email(self, email: str, otp: str):
    """
    Send OTP for changing/resetting password.
    """
    subject = 'Your IT Onboarding Portal OTP'
    body = f"""
Dear User,

You requested a password change/reset for your IT Onboarding Portal account.

Your One-Time Password (OTP) is: {otp}

This OTP is valid for 10 minutes.

If you did not request this, please ignore this email.

Regards,
IT Team
"""
    try:
        send_mail(
            subject=subject,
            message=body.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
        logger.info('OTP email sent to %s.', email)
    except Exception as exc:
        logger.error('OTP email failed for %s: %s', email, exc)
        raise self.retry(exc=exc)

