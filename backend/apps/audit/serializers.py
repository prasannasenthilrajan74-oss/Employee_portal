"""
Audit log serializer and view.
"""
from rest_framework import serializers
from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.name', read_only=True, default=None)
    user_emp_id = serializers.CharField(source='user.emp_id', read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = [
            'id', 'user_id', 'user_name', 'user_emp_id',
            'action', 'resource_type', 'resource_id',
            'old_value', 'new_value', 'timestamp', 'ip_address',
        ]
        read_only_fields = fields
