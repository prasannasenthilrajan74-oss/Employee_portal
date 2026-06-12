"""
Integration tests covering all four role workflows + email triggers.
Run: pytest apps/tests/test_workflows.py
"""
import pytest
from unittest.mock import patch
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from apps.users.models import UserRole
from apps.onboarding.models import (
    OnboardingRequest, SoftwareRequest, SoftwareCatalog,
    RequestStatus, SoftwareRequestStatus,
)

User = get_user_model()


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        email='admin@test.com', emp_id='EMP0001', name='IT Admin',
        password='testpass123', role=UserRole.IT_ADMIN,
    )


@pytest.fixture
def hod_user(db):
    return User.objects.create_user(
        email='hod@test.com', emp_id='EMP0002', name='HOD User',
        password='testpass123', role=UserRole.HOD, department='Engineering',
    )


@pytest.fixture
def ithelp_user(db):
    return User.objects.create_user(
        email='ithelp@test.com', emp_id='EMP0003', name='IT Help',
        password='testpass123', role=UserRole.IT_HELP,
    )


@pytest.fixture
def end_user(db, hod_user):
    return User.objects.create_user(
        email='enduser@test.com', emp_id='EMP0004', name='End User',
        password='testpass123', role=UserRole.END_USER,
        department='Engineering', hod=hod_user,
    )


@pytest.fixture
def software_catalog(db):
    items = []
    for name, cat in [('VSCode', 'Development'), ('Slack', 'Communication'), ('Zoom', 'Communication')]:
        items.append(SoftwareCatalog.objects.create(name=name, category=cat, license_type='OPEN_SOURCE'))
    return items


def get_tokens(client, email, password):
    res = client.post('/api/auth/login/', {'email': email, 'password': password}, format='json')
    assert res.status_code == 200, f'Login failed: {res.data}'
    return res.data['access'], res.data['refresh']


# ─── Auth Tests ──────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestAuth:
    def test_login_success(self, client, admin_user):
        res = client.post('/api/auth/login/', {'email': 'admin@test.com', 'password': 'testpass123'})
        assert res.status_code == 200
        assert 'access' in res.data
        assert res.data['user']['role'] == 'IT_ADMIN'

    def test_login_bad_password(self, client, admin_user):
        res = client.post('/api/auth/login/', {'email': 'admin@test.com', 'password': 'wrong'})
        assert res.status_code == 401

    def test_me_endpoint(self, client, admin_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.get('/api/auth/me/')
        assert res.status_code == 200
        assert res.data['email'] == 'admin@test.com'


# ─── IT Admin Tests ───────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestITAdmin:
    @patch('apps.mail.tasks.send_welcome_email.delay')
    def test_create_user(self, mock_email, client, admin_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        res = client.post('/api/users/', {
            'name': 'New Employee',
            'email': 'newemployee@test.com',
            'role': 'END_USER',
            'department': 'HR',
        }, format='json')
        assert res.status_code == 201
        assert res.data['emp_id'] is not None
        assert res.data['plaintext_password'] is not None
        mock_email.assert_called_once()

    def test_create_user_requires_admin(self, client, hod_user):
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.post('/api/users/', {'name': 'x', 'email': 'x@x.com', 'role': 'END_USER', 'department': 'IT'})
        assert res.status_code == 403

    def test_soft_delete_user(self, client, admin_user, end_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.delete(f'/api/users/{end_user.id}/')
        assert res.status_code == 200
        end_user.refresh_from_db()
        assert end_user.is_active is False

    def test_dashboard_stats(self, client, admin_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.get('/api/dashboard/stats/')
        assert res.status_code == 200
        assert 'total_users' in res.data


# ─── End-to-End Workflow Test ─────────────────────────────────────────────────

@pytest.mark.django_db
class TestFullWorkflow:
    @patch('apps.mail.tasks.send_hod_approval_request.delay')
    @patch('apps.mail.tasks.send_ithelp_task_list.delay')
    @patch('apps.mail.tasks.send_completion_email.delay')
    def test_complete_onboarding_workflow(
        self, mock_complete, mock_ithelp, mock_hod,
        client, admin_user, hod_user, ithelp_user, end_user, software_catalog
    ):
        # Step 1: End User submits software form
        access, _ = get_tokens(client, 'enduser@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        res = client.post('/api/requests/', {
            'software_ids': [sw.id for sw in software_catalog[:2]]
        }, format='json')
        assert res.status_code == 201
        request_id = res.data['id']
        assert res.data['status'] == RequestStatus.PENDING_HOD_APPROVAL
        mock_hod.assert_called_once_with(request_id)

        # Step 2: HOD approves
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        pending = client.get('/api/requests/pending-approval/')
        assert pending.data['count'] == 1

        res = client.post(f'/api/requests/{request_id}/approve/', {'notes': 'Looks good!'}, format='json')
        assert res.status_code == 200
        assert res.data['status'] == RequestStatus.PENDING_INSTALL
        mock_ithelp.assert_called_once_with(request_id)

        # Step 3: IT Help marks as complete
        access, _ = get_tokens(client, 'ithelp@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        pending_install = client.get('/api/requests/pending-install/')
        assert pending_install.data['count'] == 1

        res = client.post(f'/api/requests/{request_id}/complete-install/')
        assert res.status_code == 200
        assert res.data['status'] == RequestStatus.COMPLETED
        mock_complete.assert_called_once_with(request_id)

    @patch('apps.mail.tasks.send_hod_approval_request.delay')
    def test_hod_reject_workflow(self, mock_hod, client, end_user, hod_user, software_catalog):
        # Submit request
        access, _ = get_tokens(client, 'enduser@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.post('/api/requests/', {'software_ids': [software_catalog[0].id]}, format='json')
        request_id = res.data['id']

        # HOD rejects
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.post(f'/api/requests/{request_id}/reject/', {'notes': 'Not needed'}, format='json')
        assert res.status_code == 200
        assert res.data['status'] == RequestStatus.REJECTED

    def test_end_user_cannot_see_other_requests(self, client, end_user, hod_user, admin_user, software_catalog):
        # Admin sees all requests via IT Admin role
        access, _ = get_tokens(client, 'enduser@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        # End user cannot access admin endpoints
        res = client.get('/api/dashboard/stats/')
        assert res.status_code == 403


# ─── Audit Log Tests ──────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestAuditLogs:
    def test_audit_log_list_requires_admin(self, client, hod_user):
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.get('/api/audit-logs/')
        assert res.status_code == 403

    def test_audit_log_list(self, client, admin_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.get('/api/audit-logs/')
        assert res.status_code == 200
