"""
URL configuration for IT Onboarding Portal.
"""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

urlpatterns = [
    path('admin/', admin.site.urls),

    # API schema / docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Auth endpoints
    path('api/auth/', include('apps.users.urls')),

    # Onboarding / requests / software
    path('api/', include('apps.onboarding.urls')),

    # Audit logs
    path('api/', include('apps.audit.urls')),
]
