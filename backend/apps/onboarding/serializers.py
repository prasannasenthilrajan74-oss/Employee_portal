"""
Serializers for onboarding requests, software catalog, and approvals.
"""
from rest_framework import serializers
from apps.onboarding.models import (
    OnboardingRequest,
    SoftwareRequest,
    SoftwareCatalog,
    Approval,
    SoftwareUsage,
    RequestStatus,
    SoftwareRequestStatus,
)


class SoftwareCatalogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SoftwareCatalog
        fields = ['id', 'name', 'category', 'vendor', 'license_type', 'is_active']
        read_only_fields = ['id']


class SoftwareRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = SoftwareRequest
        fields = [
            'id', 'request', 'software', 'software_name',
            'category', 'license_type', 'status', 'created_at',
        ]
        read_only_fields = ['id', 'request', 'created_at']


class SoftwareRequestCreateSerializer(serializers.Serializer):
    """Used when submitting the onboarding form — accepts catalog IDs."""
    software_ids = serializers.PrimaryKeyRelatedField(
        queryset=SoftwareCatalog.objects.filter(is_active=True),
        many=True,
        allow_empty=False,
    )


class ApprovalSerializer(serializers.ModelSerializer):
    approver_name = serializers.CharField(source='approver.name', read_only=True, default=None)

    class Meta:
        model = Approval
        fields = ['id', 'request', 'approver', 'approver_name', 'role', 'action', 'notes', 'created_at']
        read_only_fields = ['id', 'request', 'approver', 'role', 'created_at']


class OnboardingRequestListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""
    user_name = serializers.CharField(source='user.name', read_only=True)
    user_emp_id = serializers.CharField(source='user.emp_id', read_only=True)
    user_department = serializers.CharField(source='user.department', read_only=True)
    user_plant = serializers.CharField(source='user.plant', read_only=True)
    software_count = serializers.IntegerField(
        source='software_requests.count', read_only=True
    )

    class Meta:
        model = OnboardingRequest
        fields = [
            'id', 'user_id', 'user_name', 'user_emp_id', 'user_department', 'user_plant',
            'status', 'software_count', 'created_at', 'hod_approval_date', 'completed_date',
        ]


class OnboardingRequestDetailSerializer(serializers.ModelSerializer):
    """Full serializer with nested software requests and approvals."""
    user_name = serializers.CharField(source='user.name', read_only=True)
    user_emp_id = serializers.CharField(source='user.emp_id', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_department = serializers.CharField(source='user.department', read_only=True)
    user_plant = serializers.CharField(source='user.plant', read_only=True)
    software_requests = SoftwareRequestSerializer(many=True, read_only=True)
    approvals = ApprovalSerializer(many=True, read_only=True)

    class Meta:
        model = OnboardingRequest
        fields = [
            'id', 'user_id', 'user_name', 'user_emp_id', 'user_email', 'user_department', 'user_plant',
            'status', 'software_requests', 'approvals',
            'created_at', 'hod_approval_date', 'completed_date',
        ]


class SubmitOnboardingSerializer(serializers.Serializer):
    """
    Used by End User to submit their onboarding form.
    Accepts a list of software catalog IDs.
    """
    software_ids = serializers.PrimaryKeyRelatedField(
        queryset=SoftwareCatalog.objects.filter(is_active=True),
        many=True,
        allow_empty=False,
    )




class ApproveRejectSerializer(serializers.Serializer):
    """Used by HOD to approve or reject a request."""
    notes = serializers.CharField(required=False, allow_blank=True, default='')
    rejected_software_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list
    )



class UpdateSoftwareStatusSerializer(serializers.Serializer):
    """Used by IT Help to mark individual software as installed or rejected."""
    software_request_id = serializers.IntegerField()
    status = serializers.ChoiceField(choices=[
        SoftwareRequestStatus.INSTALLED,
        SoftwareRequestStatus.REJECTED,
    ])
