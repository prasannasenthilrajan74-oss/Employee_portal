"""
URL patterns for all onboarding and dashboard endpoints.
"""
from django.urls import path
from apps.onboarding.views import (
    SoftwareCatalogListView,
    SoftwareCatalogDetailView,
    SubmitOnboardingRequestView,
    MyRequestView,
    MyRequestsListView,
    UserSoftwareStatusView,
    RequestDetailView,
    PendingApprovalListView,
    HODRequestHistoryView,
    ApproveRequestView,
    RejectRequestView,
    PendingInstallListView,
    UpdateSoftwareStatusView,
    CompleteInstallView,
    DashboardStatsView,
    SoftwareUsageChartView,
    RequestStatusChartView,
    AdminUserListCreateView,
    AdminUserDetailView,
    UserExportCSVView,
)

urlpatterns = [
    # Software catalog
    path('software/catalog/', SoftwareCatalogListView.as_view(), name='software-catalog'),
    path('software/catalog/<int:pk>/', SoftwareCatalogDetailView.as_view(), name='software-catalog-detail'),


    # End User
    path('requests/', SubmitOnboardingRequestView.as_view(), name='submit-request'),
    path('requests/my-request/', MyRequestView.as_view(), name='my-request'),
    path('requests/my-requests/', MyRequestsListView.as_view(), name='my-requests-list'),
    path('requests/user-software-status/', UserSoftwareStatusView.as_view(), name='user-software-status'),

    # HOD
    path('requests/pending-approval/', PendingApprovalListView.as_view(), name='pending-approval'),
    path('requests/history/', HODRequestHistoryView.as_view(), name='hod-history'),

    # IT Help
    path('requests/pending-install/', PendingInstallListView.as_view(), name='pending-install'),

    # Shared detail view (role-filtered internally)
    path('requests/<int:pk>/', RequestDetailView.as_view(), name='request-detail'),

    # HOD actions
    path('requests/<int:pk>/approve/', ApproveRequestView.as_view(), name='approve-request'),
    path('requests/<int:pk>/reject/', RejectRequestView.as_view(), name='reject-request'),

    # IT Help actions
    path('requests/<int:pk>/complete-install/', CompleteInstallView.as_view(), name='complete-install'),
    path('requests/<int:pk>/update-software-status/', UpdateSoftwareStatusView.as_view(), name='update-software-status'),

    # IT Admin dashboard
    path('dashboard/stats/', DashboardStatsView.as_view(), name='dashboard-stats'),
    path('dashboard/software-usage/', SoftwareUsageChartView.as_view(), name='software-usage-chart'),
    path('dashboard/request-status/', RequestStatusChartView.as_view(), name='request-status-chart'),

    # IT Admin user management
    path('users/export/', UserExportCSVView.as_view(), name='user-export'),
    path('users/', AdminUserListCreateView.as_view(), name='user-list-create'),
    path('users/<int:pk>/', AdminUserDetailView.as_view(), name='user-detail'),
]
