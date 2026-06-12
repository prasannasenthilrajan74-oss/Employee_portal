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
        }
        return data


class UserListSerializer(serializers.ModelSerializer):
    """Read-only serializer for listing users (safe fields only)."""
    hod_name = serializers.CharField(source='hod.name', read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            'id', 'emp_id', 'email', 'name', 'role',
            'department', 'hod_id', 'hod_name',
            'is_active', 'created_at', 'updated_at',
        ]
        read_only_fields = fields


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Used by IT Admin to create new user accounts.
    Auto-generates emp_id and a random initial password.
    Returns the plaintext password once so IT Admin can share credentials.
    """
    password = serializers.CharField(write_only=True, required=False)
    plaintext_password = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'emp_id', 'email', 'name', 'role',
            'department', 'hod', 'password', 'plaintext_password',
        ]
        extra_kwargs = {
            'emp_id': {'required': False},
            'hod': {'required': False},
        }

    def _generate_emp_id(self):
        """Generate sequential employee ID like EMP0042."""
        last = User.objects.order_by('-id').first()
        next_num = (last.id + 1) if last else 1
        return f'EMP{next_num:04d}'

    def _generate_password(self, length=12):
        alphabet = string.ascii_letters + string.digits + '!@#$%'
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password', None) or self._generate_password()
        if not validated_data.get('emp_id'):
            validated_data['emp_id'] = self._generate_emp_id()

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
            'department', 'hod_id', 'hod_name', 'is_active',
        ]
        read_only_fields = fields
