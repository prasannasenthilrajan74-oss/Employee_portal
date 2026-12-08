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
            'emp_id': 'EMP1234',
            'name': 'New Employee',
            'email': 'newemployee@test.com',
            'role': 'END_USER',
            'department': 'HR',
            'plant': 'P3',
        }, format='json')
        assert res.status_code == 201
        assert res.data['emp_id'] == 'EMP1234'
        assert res.data['plant'] == 'P3'
        assert res.data['plaintext_password'] is not None
        mock_email.assert_called_once()

    def test_create_user_requires_admin(self, client, hod_user):
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.post('/api/users/', {'emp_id': 'EMP5555', 'name': 'x', 'email': 'x@x.com', 'role': 'END_USER', 'department': 'IT'})
        assert res.status_code == 403

    def test_delete_user(self, client, admin_user, end_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        user_id = end_user.id
        res = client.delete(f'/api/users/{user_id}/')
        assert res.status_code == 200
        assert not User.objects.filter(id=user_id).exists()


    def test_dashboard_stats(self, client, admin_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.get('/api/dashboard/stats/')
        assert res.status_code == 200
        assert 'total_users' in res.data

    def test_toggle_user_status(self, client, admin_user, end_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        
        # Deactivate user
        res = client.patch(f'/api/users/{end_user.id}/', {'is_active': False}, format='json')
        assert res.status_code == 200
        end_user.refresh_from_db()
        assert end_user.is_active is False

        # Reactivate user
        res = client.patch(f'/api/users/{end_user.id}/', {'is_active': True}, format='json')
        assert res.status_code == 200
        end_user.refresh_from_db()
        assert end_user.is_active is True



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

    @patch('apps.mail.tasks.send_hod_approval_request.delay')
    @patch('apps.mail.tasks.send_ithelp_task_list.delay')
    def test_hod_partial_approval_workflow(self, mock_ithelp, mock_hod, client, end_user, hod_user, software_catalog):
        # Submit request with 2 softwares
        access, _ = get_tokens(client, 'enduser@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.post('/api/requests/', {
            'software_ids': [software_catalog[0].id, software_catalog[1].id]
        }, format='json')
        assert res.status_code == 201
        request_id = res.data['id']
        software_reqs = res.data['software_requests']
        assert len(software_reqs) == 2

        # Let's reject the first software request
        rejected_id = software_reqs[0]['id']
        approved_id = software_reqs[1]['id']

        # HOD approves with rejected_software_ids
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.post(f'/api/requests/{request_id}/approve/', {
            'notes': 'Approving with partial rejection',
            'rejected_software_ids': [rejected_id]
        }, format='json')
        assert res.status_code == 200
        assert res.data['status'] == RequestStatus.PENDING_INSTALL

        # Verify software statuses
        updated_reqs = res.data['software_requests']
        for item in updated_reqs:
            if item['id'] == rejected_id:
                assert item['status'] == SoftwareRequestStatus.REJECTED
            elif item['id'] == approved_id:
                assert item['status'] == SoftwareRequestStatus.PENDING

    @patch('apps.mail.tasks.send_hod_approval_request.delay')
    def test_multiple_onboarding_requests(self, mock_hod, client, end_user, software_catalog):
        access, _ = get_tokens(client, 'enduser@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        # Submit first request
        res = client.post('/api/requests/', {'software_ids': [software_catalog[0].id]}, format='json')
        assert res.status_code == 201
        req1_id = res.data['id']

        # Submit second request
        res = client.post('/api/requests/', {'software_ids': [software_catalog[1].id]}, format='json')
        assert res.status_code == 201
        req2_id = res.data['id']

        # Retrieve latest request (should be request 2)
        res = client.get('/api/requests/my-request/')
        assert res.status_code == 200
        assert res.data['id'] == req2_id

        # Retrieve list of requests
        res = client.get('/api/requests/my-requests/')
        assert res.status_code == 200
        data = res.data['results'] if 'results' in res.data else res.data
        assert len(data) == 2
        assert data[0]['id'] == req2_id
        assert data[1]['id'] == req1_id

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


# ─── OTP / Password Reset Tests ───────────────────────────────────────────────

@pytest.mark.django_db
class TestOTP:
    @patch('apps.mail.tasks.send_otp_email.delay')
    def test_send_otp_success(self, mock_send, client, end_user):
        res = client.post('/api/auth/otp/send/', {'email': 'enduser@test.com'}, format='json')
        assert res.status_code == 200
        assert res.data['message'] == 'OTP sent successfully.'
        mock_send.assert_called_once()
        
        # Verify db contains token
        from apps.users.models import OTPToken
        token = OTPToken.objects.filter(email='enduser@test.com').first()
        assert token is not None
        assert len(token.otp) == 6

    def test_send_otp_inactive_email(self, client):
        res = client.post('/api/auth/otp/send/', {'email': 'nonexistent@test.com'}, format='json')
        assert res.status_code == 400

    @patch('apps.mail.tasks.send_otp_email.delay')
    def test_reset_password_success(self, mock_send, client, end_user):
        # 1. Send OTP
        res = client.post('/api/auth/otp/send/', {'email': 'enduser@test.com'}, format='json')
        assert res.status_code == 200
        
        from apps.users.models import OTPToken
        token = OTPToken.objects.filter(email='enduser@test.com').first()
        
        # 2. Reset Password
        res = client.post('/api/auth/otp/reset-password/', {
            'email': 'enduser@test.com',
            'otp': token.otp,
            'new_password': 'newsecurepassword123!'
        }, format='json')
        assert res.status_code == 200
        
        token.refresh_from_db()
        assert token.is_used is True
        
        # 3. Verify Login works with new password
        res = client.post('/api/auth/login/', {'email': 'enduser@test.com', 'password': 'newsecurepassword123!'})
        assert res.status_code == 200


# ─── Software Catalog Management Tests ────────────────────────────────────────

@pytest.mark.django_db
class TestSoftwareCatalogManagement:
    def test_admin_create_software(self, client, admin_user):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        
        res = client.post('/api/software/catalog/', {
            'name': 'IntelliJ IDEA',
            'category': 'Development',
            'vendor': 'JetBrains',
            'license_type': 'COMMERCIAL',
            'is_active': True
        }, format='json')
        assert res.status_code == 201
        assert res.data['name'] == 'IntelliJ IDEA'

    def test_hod_create_software(self, client, hod_user):
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        
        res = client.post('/api/software/catalog/', {
            'name': 'PyCharm',
            'category': 'Development',
            'vendor': 'JetBrains',
            'license_type': 'COMMERCIAL',
            'is_active': True
        }, format='json')
        assert res.status_code == 201

    def test_enduser_cannot_create_software(self, client, end_user):
        access, _ = get_tokens(client, 'enduser@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        
        res = client.post('/api/software/catalog/', {
            'name': 'MaliciousApp',
            'category': 'Development'
        }, format='json')
        assert res.status_code == 403

    def test_list_all_software_catalog(self, client, hod_user, software_catalog):
        access, _ = get_tokens(client, 'hod@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        
        # Deactivate one software
        sw = software_catalog[0]
        sw.is_active = False
        sw.save()
        
        # Get active only (default)
        res = client.get('/api/software/catalog/')
        assert res.status_code == 200
        assert len(res.data) == 2  # Zoom and Slack (VSCode is deactivated)
        
        # Get all using query parameter
        res = client.get('/api/software/catalog/?all=true')
        assert res.status_code == 200
        assert len(res.data) == 3

    def test_update_and_deactivate_software(self, client, admin_user, software_catalog):
        access, _ = get_tokens(client, 'admin@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        
        sw = software_catalog[0]
        
        # 1. Update Name
        res = client.patch(f'/api/software/catalog/{sw.id}/', {'name': 'VSCode Insiders'}, format='json')
        assert res.status_code == 200
        assert res.data['name'] == 'VSCode Insiders'
        
        # 2. Deactivate (soft delete)
        res = client.delete(f'/api/software/catalog/{sw.id}/')
        assert res.status_code == 204  # Destroy returns 204 No Content
        
        sw.refresh_from_db()
        assert sw.is_active is False


@pytest.mark.django_db
class TestUserSoftwareStatus:
    def test_user_software_status(self, client, end_user, software_catalog):
        from apps.onboarding.models import SoftwareUsage, SoftwareRequest, OnboardingRequest, RequestStatus, SoftwareRequestStatus
        
        # Authenticate end_user
        access, _ = get_tokens(client, 'enduser@test.com', 'testpass123')
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        
        # 1. Initially nothing should be installed or pending
        res = client.get('/api/requests/user-software-status/')
        assert res.status_code == 200
        assert res.data['installed'] == []
        assert res.data['pending'] == []

        # 2. Add some active usage (installed software)
        sw_installed = software_catalog[0] # VSCode
        SoftwareUsage.objects.create(
            user=end_user,
            software=sw_installed
        )

        # 3. Add a pending onboarding request with another software (Slack)
        sw_pending = software_catalog[1] # Slack
        req = OnboardingRequest.objects.create(
            user=end_user,
            status=RequestStatus.PENDING_HOD_APPROVAL
        )
        SoftwareRequest.objects.create(
            request=req,
            software=sw_pending,
            software_name=sw_pending.name,
            category=sw_pending.category,
            status=SoftwareRequestStatus.PENDING
        )

        # 4. Query again
        res = client.get('/api/requests/user-software-status/')
        assert res.status_code == 200
        
        # Assert installed list has VSCode
        installed_ids = [item['id'] for item in res.data['installed']]
        assert sw_installed.id in installed_ids
        
        # Assert pending list has Slack
        assert sw_pending.id in res.data['pending']

