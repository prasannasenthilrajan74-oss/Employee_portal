"""Audit app URL patterns."""
from django.urls import path
from apps.audit.views import AuditLogListView, AuditLogExportCSVView

urlpatterns = [
    path('audit-logs/', AuditLogListView.as_view(), name='audit-log-list'),
    path('audit-logs/export/', AuditLogExportCSVView.as_view(), name='audit-log-export'),
]
