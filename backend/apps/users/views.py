"""
Auth and user management views.
"""
import logging
from django.contrib.auth import get_user_model
from rest_framework import status, generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from apps.users.serializers import (
    CustomTokenObtainPairSerializer,
    UserCreateSerializer,
    UserListSerializer,
    UserProfileSerializer,
)
from apps.users.permissions import IsITAdmin
from apps.mail.tasks import send_welcome_email

logger = logging.getLogger(__name__)
User = get_user_model()


class LoginView(TokenObtainPairView):
    """
    POST /api/auth/login
    Returns access + refresh tokens with role embedded.
    """
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer


class LogoutView(APIView):
    """
    POST /api/auth/logout
    Blacklists the refresh token to invalidate the session.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'error': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)
        except TokenError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class MeView(APIView):
    """
    GET /api/auth/me
    Returns current authenticated user's profile.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)


# ─── IT Admin User Management ─────────────────────────────────────────────────

class UserListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/users  — List all users (IT Admin)
    POST /api/users  — Create a new user + trigger welcome email (IT Admin)
    """
    permission_classes = [IsITAdmin]
    queryset = User.objects.select_related('hod').order_by('-created_at')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == 'true')
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(emp_id__icontains=search)
        return qs

    def perform_create(self, serializer):
        user = serializer.save()
        # Fire async welcome email
        send_welcome_email.delay(user.id, user.plaintext_password)
        logger.info('Created user %s, welcome email queued.', user.emp_id)


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/users/{id}  — Get user details (IT Admin)
    DELETE /api/users/{id}  — Soft-delete user (IT Admin)
    """
    permission_classes = [IsITAdmin]
    queryset = User.objects.all()
    serializer_class = UserListSerializer
    http_method_names = ['get', 'delete']

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user == request.user:
            return Response(
                {'error': 'You cannot delete your own account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.soft_delete()
        logger.info('User %s soft-deleted by %s.', user.emp_id, request.user.emp_id)
        return Response(
            {'message': f'User {user.emp_id} has been deactivated.'},
            status=status.HTTP_200_OK,
        )
