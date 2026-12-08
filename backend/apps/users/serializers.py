"""
Serializers for user authentication and management.
"""
import secrets
import string
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Extends the default JWT token serializer to embed the user's role
    and basic profile info into the access token claims.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Custom claims
        token['role'] = user.role
        token['emp_id'] = user.emp_id
        token['name'] = user.name
        token['email'] = user.email
        token['plant'] = user.plant
        return token

    def validate(self, attrs):
        # Allow login by email (default) – override field to accept email
        data = super().validate(attrs)
        user = self.user
        data['user'] = {
            'id': user.id,
            'emp_id': user.emp_id,
            'name': user.name,
            'email': user.email,
            'role': user.role,
            'department': user.department,
            'plant': user.plant,
        }
        return data


class UserListSerializer(serializers.ModelSerializer):
    """Read-only serializer for listing users (safe fields only)."""
    hod_name = serializers.CharField(source='hod.name', read_only=True, default=None)
    applications = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'emp_id', 'email', 'name', 'role',
            'department', 'plant', 'hod_id', 'hod_name',
            'is_active', 'created_at', 'updated_at', 'applications',
        ]
        read_only_fields = fields

    def get_applications(self, obj):
        if hasattr(obj, 'active_usages'):
            return [usage.software.name for usage in obj.active_usages if usage.software]
        return list(obj.software_usages.filter(unassigned_date__isnull=True).values_list('software__name', flat=True))


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Used by IT Admin to create new user accounts.
    Requires manual emp_id input and auto-generates a random initial password.
    Returns the plaintext password once so IT Admin can share credentials.
    """
    password = serializers.CharField(write_only=True, required=False)
    plaintext_password = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'emp_id', 'email', 'name', 'role',
            'department', 'plant', 'hod', 'password', 'plaintext_password',
        ]
        extra_kwargs = {
            'emp_id': {'required': True},
            'hod': {'required': False},
        }

    def _generate_password(self, length=12):
        alphabet = string.ascii_letters + string.digits + '!@#$%'
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password', None) or self._generate_password()
        user = User(**validated_data)
        user.set_password(password)
        user.save()

        # Attach plaintext password to instance so view can return it once
        user.plaintext_password = password
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Returned by GET /api/auth/me."""
    hod_name = serializers.CharField(source='hod.name', read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            'id', 'emp_id', 'email', 'name', 'role',
            'department', 'plant', 'hod_id', 'hod_name', 'is_active',
        ]
        read_only_fields = fields


class SendOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        if not User.objects.filter(email=value, is_active=True).exists():
            raise serializers.ValidationError('No active user with this email address exists.')
        return value


class ResetPasswordWithOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6, min_length=6)
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        # We can pass a dummy user or validate password against the validators
        # Let's perform validation using Django's validate_password
        validate_password(value)
        return value

