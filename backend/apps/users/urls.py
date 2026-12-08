"""
URL patterns for auth and user management endpoints.
"""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.users.views import (
    LoginView,
    LogoutView,
    MeView,
    UserListCreateView,
    UserDetailView,
    SendOTPView,
    ResetPasswordWithOTPView,
)

urlpatterns = [
    # Auth
    path('login/', LoginView.as_view(), name='auth-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('me/', MeView.as_view(), name='auth-me'),

    # Password Reset/Change via Mail OTP
    path('otp/send/', SendOTPView.as_view(), name='auth-otp-send'),
    path('otp/reset-password/', ResetPasswordWithOTPView.as_view(), name='auth-otp-reset-password'),
]

