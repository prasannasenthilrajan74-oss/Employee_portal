"""
Audit log views — IT Admin only.
"""
import csv
from django.http import StreamingHttpResponse
from django.utils.dateparse import parse_date
from django.utils import timezone
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.users.permissions import IsITAdmin


class AuditLogListView(generics.ListAPIView):
    """
    GET /api/audit-logs
    IT Admin can filter by date_from, date_to, user_id, action.
    Paginated (20 per page).
    """
    permission_classes = [IsITAdmin]
    serializer_class = AuditLogSerializer
    ordering_fields = ['timestamp']
    ordering = ['-timestamp']

    def get_queryset(self):
        qs = AuditLog.objects.select_related('user').order_by('-timestamp')
        params = self.request.query_params

        date_from = params.get('date_from')
        date_to = params.get('date_to')
        user_id = params.get('user_id')
        action = params.get('action')

        if date_from:
            parsed = parse_date(date_from)
            if parsed:
                qs = qs.filter(timestamp__date__gte=parsed)
        if date_to:
            parsed = parse_date(date_to)
            if parsed:
                qs = qs.filter(timestamp__date__lte=parsed)
        if user_id:
            qs = qs.filter(user_id=user_id)
        if action:
            qs = qs.filter(action__icontains=action)

        return qs


class AuditLogExportCSVView(APIView):
    """
    GET /api/audit-logs/export
    Streams audit log as CSV download. Applies the same filters.
    """
    permission_classes = [IsITAdmin]

    def get(self, request):
        qs = AuditLog.objects.select_related('user').order_by('-timestamp')
        params = request.query_params

        date_from = params.get('date_from')
        date_to = params.get('date_to')
        user_id = params.get('user_id')
        action = params.get('action')

        if date_from:
            parsed = parse_date(date_from)
            if parsed:
                qs = qs.filter(timestamp__date__gte=parsed)
        if date_to:
            parsed = parse_date(date_to)
            if parsed:
                qs = qs.filter(timestamp__date__lte=parsed)
        if user_id:
            qs = qs.filter(user_id=user_id)
        if action:
            qs = qs.filter(action__icontains=action)

        def row_generator():
            header = ['ID', 'Timestamp', 'User', 'Emp ID', 'Action', 'Resource Type', 'Resource ID', 'IP']
            yield ','.join(header) + '\n'
            for log in qs.iterator(chunk_size=500):
                row = [
                    str(log.id),
                    log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    log.user.name if log.user else '',
                    log.user.emp_id if log.user else '',
                    log.action,
                    log.resource_type,
                    log.resource_id,
                    log.ip_address or '',
                ]
                yield ','.join(f'"{v}"' for v in row) + '\n'

        response = StreamingHttpResponse(row_generator(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'
        return response
