"""
URL configuration for IT Onboarding Portal.
"""
from django.urls import path, include


urlpatterns = [
    # Auth endpoints
    path('api/auth/', include('apps.users.urls')),

    # Onboarding / requests / software
    path('api/', include('apps.onboarding.urls')),

    # Audit logs
    path('api/', include('apps.audit.urls')),
]
