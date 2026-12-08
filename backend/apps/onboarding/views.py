"""
Onboarding views covering all four roles:
- End User: submit request, view own request, catalog
- HOD: pending approvals, approve/reject
- IT Help: pending installations, complete, update software status
- IT Admin: dashboard stats, software usage chart, user management
"""
import logging
import csv
import io
from django.http import StreamingHttpResponse
from django.utils import timezone
from django.db.models import Count, Q, Prefetch
from django.contrib.auth import get_user_model
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.onboarding.models import (
    OnboardingRequest,
    SoftwareRequest,
    SoftwareCatalog,
    Approval,
    SoftwareUsage,
    RequestStatus,
    SoftwareRequestStatus,
)
from apps.onboarding.serializers import (
    SoftwareCatalogSerializer,
    OnboardingRequestListSerializer,
    OnboardingRequestDetailSerializer,
    SubmitOnboardingSerializer,
    ApproveRejectSerializer,
    UpdateSoftwareStatusSerializer,
)
from apps.users.permissions import IsITAdmin, IsHOD, IsITHelp, IsEndUser, IsITAdminOrHOD
from apps.mail.tasks import (
    send_hod_approval_request,
    send_ithelp_task_list,
    send_completion_email,
)

logger = logging.getLogger(__name__)
User = get_user_model()


# ─────────────────────────────────────────────────────────────────────────────
#  Software Catalog (End User: read-only)
# ─────────────────────────────────────────────────────────────────────────────

class SoftwareCatalogListView(generics.ListCreateAPIView):
    """
    GET  /api/software/catalog/ — List active software (all users, or all if HOD/IT Admin requests with ?all=true)
    POST /api/software/catalog/ — Create software (HOD/IT Admin)
    """
    serializer_class = SoftwareCatalogSerializer
    pagination_class = None

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsAuthenticated()]
        return [IsITAdminOrHOD()]

    def get_queryset(self):
        user = self.request.user
        show_all = self.request.query_params.get('all', 'false').lower() == 'true'
        if show_all and user.is_authenticated and user.role in ('IT_ADMIN', 'HOD'):
            return SoftwareCatalog.objects.all().order_by('category', 'name')
        return SoftwareCatalog.objects.filter(is_active=True).order_by('category', 'name')


class SoftwareCatalogDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/software/catalog/{id}/ — Retrieve details
    PATCH  /api/software/catalog/{id}/ — Update software details
    DELETE /api/software/catalog/{id}/ — Deactivate software (soft delete)
    """
    serializer_class = SoftwareCatalogSerializer
    permission_classes = [IsITAdminOrHOD]
    queryset = SoftwareCatalog.objects.all()

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()



# ─────────────────────────────────────────────────────────────────────────────
#  End User Views
# ─────────────────────────────────────────────────────────────────────────────

class SubmitOnboardingRequestView(APIView):
    """
    POST /api/requests
    End User submits their software request form.
    Creates OnboardingRequest + SoftwareRequest rows.
    Fires HOD approval email.
    """
    permission_classes = [IsEndUser]

    def post(self, request):
        serializer = SubmitOnboardingSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        software_items = serializer.validated_data['software_ids']

        # Create request
        onboarding_req = OnboardingRequest.objects.create(
            user=request.user,
            status=RequestStatus.PENDING_HOD_APPROVAL,
        )

        # Create software sub-requests
        for catalog_item in software_items:
            SoftwareRequest.objects.create(
                request=onboarding_req,
                software=catalog_item,
                software_name=catalog_item.name,
                category=catalog_item.category,
                license_type=catalog_item.license_type,
            )

        # Async email to HOD
        send_hod_approval_request.delay(onboarding_req.id)
        logger.info('Onboarding request #%s submitted by %s.', onboarding_req.id, request.user.emp_id)

        return Response(
            OnboardingRequestDetailSerializer(onboarding_req).data,
            status=status.HTTP_201_CREATED,
        )


class MyRequestView(generics.RetrieveAPIView):
    """GET /api/requests/my-request — End User's latest request."""
    permission_classes = [IsEndUser]
    serializer_class = OnboardingRequestDetailSerializer

    def get_object(self):
        obj = OnboardingRequest.objects.prefetch_related(
            'software_requests', 'approvals__approver'
        ).filter(user=self.request.user).order_by('-created_at').first()
        if not obj:
            from rest_framework.exceptions import NotFound
            raise NotFound('No onboarding request found.')
        return obj


class MyRequestsListView(generics.ListAPIView):
    """GET /api/requests/my-requests — List of all onboarding requests for the End User."""
    permission_classes = [IsEndUser]
    serializer_class = OnboardingRequestListSerializer

    def get_queryset(self):
        return OnboardingRequest.objects.filter(user=self.request.user).order_by('-created_at')


class UserSoftwareStatusView(APIView):
    """GET /api/requests/user-software-status/ — Active and pending software details for the End User."""
    permission_classes = [IsEndUser]

    def get(self, request):
        # 1. Active usages (installed)
        active_usages = SoftwareUsage.objects.filter(
            user=request.user,
            unassigned_date__isnull=True
        ).select_related('software')

        installed_list = []
        for usage in active_usages:
            if usage.software:
                installed_list.append({
                    'id': usage.software.id,
                    'name': usage.software.name,
                    'category': usage.software.category
                })

        # 2. Pending requests (requested but not yet installed/completed/rejected)
        pending_ids = SoftwareRequest.objects.filter(
            request__user=request.user,
            request__status__in=[
                RequestStatus.CREATED,
                RequestStatus.PENDING_HOD_APPROVAL,
                RequestStatus.APPROVED,
                RequestStatus.PENDING_INSTALL
            ],
            status=SoftwareRequestStatus.PENDING
        ).values_list('software_id', flat=True)

        return Response({
            'installed': installed_list,
            'pending': list(pending_ids)
        })



class RequestDetailView(generics.RetrieveAPIView):
    """GET /api/requests/{id} — accessible by IT Help and End User (own request)."""
    permission_classes = [IsAuthenticated]
    serializer_class = OnboardingRequestDetailSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role in ('IT_ADMIN', 'IT_HELP', 'HOD'):
            return OnboardingRequest.objects.prefetch_related(
                'software_requests', 'approvals__approver'
            ).all()
        # End user can only see their own
        return OnboardingRequest.objects.prefetch_related(
            'software_requests', 'approvals__approver'
        ).filter(user=user)


# ─────────────────────────────────────────────────────────────────────────────
#  HOD Views
# ─────────────────────────────────────────────────────────────────────────────

class PendingApprovalListView(generics.ListAPIView):
    """GET /api/requests/pending-approval — HOD sees requests from their dept."""
    permission_classes = [IsHOD]
    serializer_class = OnboardingRequestListSerializer

    def get_queryset(self):
        return OnboardingRequest.objects.filter(
            status=RequestStatus.PENDING_HOD_APPROVAL,
            user__hod=self.request.user,
        ).select_related('user').prefetch_related('software_requests')


class HODRequestHistoryView(generics.ListAPIView):
    """GET /api/requests — HOD views all requests they approved/rejected."""
    permission_classes = [IsHOD]
    serializer_class = OnboardingRequestListSerializer

    def get_queryset(self):
        return OnboardingRequest.objects.filter(
            user__hod=self.request.user,
        ).select_related('user').order_by('-created_at')


class ApproveRequestView(APIView):
    """POST /api/requests/{id}/approve — HOD approves."""
    permission_classes = [IsHOD]

    def post(self, request, pk):
        try:
            req = OnboardingRequest.objects.get(
                pk=pk,
                status=RequestStatus.PENDING_HOD_APPROVAL,
                user__hod=request.user,
            )
        except OnboardingRequest.DoesNotExist:
            return Response({'error': 'Request not found or not eligible for approval.'}, status=404)

        serializer = ApproveRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        rejected_ids = serializer.validated_data.get('rejected_software_ids', [])
        if rejected_ids:
            SoftwareRequest.objects.filter(
                request=req,
                id__in=rejected_ids
            ).update(status=SoftwareRequestStatus.REJECTED)

        req.status = RequestStatus.PENDING_INSTALL
        req.hod_approval_date = timezone.now()
        req.save(update_fields=['status', 'hod_approval_date'])

        Approval.objects.create(
            request=req,
            approver=request.user,
            role=request.user.role,
            action='APPROVED',
            notes=serializer.validated_data['notes'],
        )

        # Async email to IT Help
        send_ithelp_task_list.delay(req.id)
        logger.info('Request #%s approved by HOD %s.', req.id, request.user.emp_id)

        return Response(OnboardingRequestDetailSerializer(req).data)


class RejectRequestView(APIView):
    """POST /api/requests/{id}/reject — HOD rejects."""
    permission_classes = [IsHOD]

    def post(self, request, pk):
        try:
            req = OnboardingRequest.objects.get(
                pk=pk,
                status=RequestStatus.PENDING_HOD_APPROVAL,
                user__hod=request.user,
            )
        except OnboardingRequest.DoesNotExist:
            return Response({'error': 'Request not found or not eligible for rejection.'}, status=404)

        serializer = ApproveRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        req.status = RequestStatus.REJECTED
        req.save(update_fields=['status'])

        Approval.objects.create(
            request=req,
            approver=request.user,
            role=request.user.role,
            action='REJECTED',
            notes=serializer.validated_data['notes'],
        )
        logger.info('Request #%s rejected by HOD %s.', req.id, request.user.emp_id)
        return Response(OnboardingRequestDetailSerializer(req).data)


# ─────────────────────────────────────────────────────────────────────────────
#  IT Help Views
# ─────────────────────────────────────────────────────────────────────────────

class PendingInstallListView(generics.ListAPIView):
    """GET /api/requests/pending-install — IT Help sees approved requests."""
    permission_classes = [IsITHelp]
    serializer_class = OnboardingRequestListSerializer

    def get_queryset(self):
        return OnboardingRequest.objects.filter(
            status=RequestStatus.PENDING_INSTALL,
        ).select_related('user').prefetch_related('software_requests')


class UpdateSoftwareStatusView(APIView):
    """POST /api/requests/{id}/update-software-status — mark individual software item."""
    permission_classes = [IsITHelp]

    def post(self, request, pk):
        try:
            req = OnboardingRequest.objects.get(pk=pk, status=RequestStatus.PENDING_INSTALL)
        except OnboardingRequest.DoesNotExist:
            return Response({'error': 'Request not found or not in PENDING_INSTALL state.'}, status=404)

        serializer = UpdateSoftwareStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            sw_req = SoftwareRequest.objects.get(
                pk=serializer.validated_data['software_request_id'],
                request=req,
            )
        except SoftwareRequest.DoesNotExist:
            return Response({'error': 'Software request not found.'}, status=404)

        sw_req.status = serializer.validated_data['status']
        sw_req.save(update_fields=['status'])

        # Track usage in software_usage table if installed
        if sw_req.status == SoftwareRequestStatus.INSTALLED and sw_req.software:
            SoftwareUsage.objects.get_or_create(
                software=sw_req.software,
                user=req.user,
                defaults={'assigned_date': timezone.now()},
            )

        return Response({'message': f'{sw_req.software_name} marked as {sw_req.status}.'})


class CompleteInstallView(APIView):
    """POST /api/requests/{id}/complete-install — mark whole request complete."""
    permission_classes = [IsITHelp]

    def post(self, request, pk):
        try:
            req = OnboardingRequest.objects.get(pk=pk, status=RequestStatus.PENDING_INSTALL)
        except OnboardingRequest.DoesNotExist:
            return Response({'error': 'Request not found or not in PENDING_INSTALL state.'}, status=404)

        req.status = RequestStatus.COMPLETED
        req.completed_date = timezone.now()
        req.save(update_fields=['status', 'completed_date'])

        Approval.objects.create(
            request=req,
            approver=request.user,
            role=request.user.role,
            action='COMPLETED',
            notes='Installation completed.',
        )

        # Async completion email to end user
        send_completion_email.delay(req.id)
        logger.info('Request #%s completed by IT Help %s.', req.id, request.user.emp_id)

        return Response(OnboardingRequestDetailSerializer(req).data)


# ─────────────────────────────────────────────────────────────────────────────
#  IT Admin Dashboard Views
# ─────────────────────────────────────────────────────────────────────────────

class DashboardStatsView(APIView):
    """GET /api/dashboard/stats — summary counts for IT Admin cards."""
    permission_classes = [IsITAdmin]

    def get(self, request):
        total_users = User.objects.filter(is_active=True).count()
        total_requests = OnboardingRequest.objects.count()
        pending_hod = OnboardingRequest.objects.filter(status=RequestStatus.PENDING_HOD_APPROVAL).count()
        pending_install = OnboardingRequest.objects.filter(status=RequestStatus.PENDING_INSTALL).count()
        completed = OnboardingRequest.objects.filter(status=RequestStatus.COMPLETED).count()
        rejected = OnboardingRequest.objects.filter(status=RequestStatus.REJECTED).count()

        return Response({
            'total_users': total_users,
            'total_requests': total_requests,
            'pending_hod_approval': pending_hod,
            'pending_install': pending_install,
            'completed': completed,
            'rejected': rejected,
        })


class SoftwareUsageChartView(APIView):
    """
    GET /api/dashboard/software-usage
    Returns data for BarChart: software name → assigned user count.
    """
    permission_classes = [IsITAdmin]

    def get(self, request):
        data = (
            SoftwareUsage.objects
            .filter(unassigned_date__isnull=True)
            .values('software__name', 'software__category')
            .annotate(user_count=Count('user', distinct=True))
            .order_by('-user_count')
        )
        return Response([
            {
                'software': item['software__name'],
                'category': item['software__category'],
                'count': item['user_count'],
            }
            for item in data
        ])


class RequestStatusChartView(APIView):
    """
    GET /api/dashboard/request-status
    Returns data for PieChart: status → count.
    """
    permission_classes = [IsITAdmin]

    def get(self, request):
        data = (
            OnboardingRequest.objects
            .values('status')
            .annotate(count=Count('id'))
        )
        return Response([{'status': item['status'], 'count': item['count']} for item in data])


# ─────────────────────────────────────────────────────────────────────────────
#  IT Admin User Management
# ─────────────────────────────────────────────────────────────────────────────

class AdminUserListCreateView(generics.ListCreateAPIView):
    """GET /api/users + POST /api/users — IT Admin manages users."""
    permission_classes = [IsITAdmin]

    def get_queryset(self):
        active_usages_prefetch = Prefetch(
            'software_usages',
            queryset=SoftwareUsage.objects.filter(unassigned_date__isnull=True).select_related('software'),
            to_attr='active_usages'
        )
        qs = User.objects.select_related('hod').prefetch_related(active_usages_prefetch).order_by('-created_at')
        
        params = self.request.query_params
        is_active = params.get('is_active')
        search = params.get('search')
        role = params.get('role')
        plant = params.get('plant')
        department = params.get('department')

        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == 'true')
        if search:
            qs = qs.filter(
                Q(name__icontains=search) |
                Q(email__icontains=search) |
                Q(emp_id__icontains=search)
            )
        if role and role != 'ALL':
            qs = qs.filter(role=role)
        if plant and plant != 'ALL':
            qs = qs.filter(plant=plant)
        if department and department != 'ALL':
            qs = qs.filter(department=department)

        return qs

    def get_serializer_class(self):
        from apps.users.serializers import UserListSerializer, UserCreateSerializer
        return UserCreateSerializer if self.request.method == 'POST' else UserListSerializer

    def perform_create(self, serializer):
        from apps.mail.tasks import send_welcome_email as _send
        user = serializer.save()
        _send.delay(user.id, user.plaintext_password)


class AdminUserDetailView(APIView):
    """
    DELETE /api/users/{id} — IT Admin soft-deletes a user
    PATCH  /api/users/{id} — IT Admin updates user active status
    """
    permission_classes = [IsITAdmin]

    def delete(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({'error': 'User not found.'}, status=404)
        if user == request.user:
            return Response({'error': 'Cannot delete yourself.'}, status=400)
        user.delete()
        return Response({'message': f'User {user.emp_id} permanently deleted.'})

    def patch(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({'error': 'User not found.'}, status=404)
        if user == request.user:
            return Response({'error': 'Cannot modify your own status.'}, status=400)
        
        is_active = request.data.get('is_active')
        if is_active is not None:
            user.is_active = bool(is_active)
            user.save(update_fields=['is_active', 'updated_at'])
            action = "activated" if user.is_active else "deactivated"
            return Response({'message': f'User {user.emp_id} has been {action}.'})
        return Response({'error': 'is_active field is required.'}, status=400)


class UserExportCSVView(APIView):
    """
    GET /api/users/export/
    Streams user database as CSV download, applying the same filters as the UI:
    search, role, plant, department.
    """
    permission_classes = [IsITAdmin]

    def get(self, request):
        active_usages_prefetch = Prefetch(
            'software_usages',
            queryset=SoftwareUsage.objects.filter(unassigned_date__isnull=True).select_related('software'),
            to_attr='active_usages'
        )
        qs = User.objects.select_related('hod').prefetch_related(active_usages_prefetch).order_by('-created_at')
        
        params = request.query_params
        is_active = params.get('is_active')
        search = params.get('search')
        role = params.get('role')
        plant = params.get('plant')
        department = params.get('department')

        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == 'true')
        if search:
            qs = qs.filter(
                Q(name__icontains=search) |
                Q(email__icontains=search) |
                Q(emp_id__icontains=search)
            )
        if role and role != 'ALL':
            qs = qs.filter(role=role)
        if plant and plant != 'ALL':
            qs = qs.filter(plant=plant)
        if department and department != 'ALL':
            qs = qs.filter(department=department)

        def row_generator():
            header = ['Employee ID', 'Name', 'Email', 'Role', 'Department', 'Plant', 'Applications Used', 'Active Status', 'Created Date']
            yield ','.join(header) + '\n'
            for u in qs.iterator(chunk_size=500):
                role_display = u.get_role_display() if hasattr(u, 'get_role_display') else u.role.replace('_', ' ')
                
                # Fetch applications assigned to user
                apps_used = [usage.software.name for usage in u.active_usages if usage.software]
                apps_display = '; '.join(apps_used)
                
                row = [
                    u.emp_id,
                    u.name,
                    u.email,
                    role_display,
                    u.department or '—',
                    u.plant or 'HO',
                    apps_display or '—',
                    'Active' if u.is_active else 'Inactive',
                    u.created_at.strftime('%Y-%m-%d %H:%M:%S') if u.created_at else '',
                ]
                output = io.StringIO()
                writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
                writer.writerow(row)
                yield output.getvalue()

        response = StreamingHttpResponse(row_generator(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="users_registry.csv"'
        return response

