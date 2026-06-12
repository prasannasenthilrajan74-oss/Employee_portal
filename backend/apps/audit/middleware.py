"""
Audit Log Middleware.
Intercepts all POST, PUT, PATCH, DELETE requests and writes an AuditLog entry
after the response is returned (so we have the response status code).
"""
import json
import logging
from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)

# Map HTTP methods to human-readable action verbs
METHOD_ACTION_MAP = {
    'POST': 'CREATE',
    'PUT': 'UPDATE',
    'PATCH': 'PARTIAL_UPDATE',
    'DELETE': 'DELETE',
}

# URL fragments to skip (health checks, token refresh, docs)
SKIP_URL_PATTERNS = [
    '/api/schema/',
    '/api/docs/',
    '/admin/',
    '/api/auth/refresh/',
]


def _get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def _extract_resource_info(path: str, method: str):
    """
    Extracts resource_type and resource_id from the URL path.
    e.g. /api/requests/42/approve/ → ('OnboardingRequest', '42')
    """
    parts = [p for p in path.strip('/').split('/') if p]
    resource_type = ''
    resource_id = ''

    if len(parts) >= 2:
        # e.g. ['api', 'users', '5'] → resource_type=User, resource_id=5
        resource_map = {
            'users': 'User',
            'requests': 'OnboardingRequest',
            'software': 'SoftwareCatalog',
            'audit-logs': 'AuditLog',
        }
        segment = parts[1] if len(parts) > 1 else ''
        resource_type = resource_map.get(segment, segment.capitalize())
        if len(parts) >= 3 and parts[2].isdigit():
            resource_id = parts[2]

    return resource_type, resource_id


class AuditLogMiddleware(MiddlewareMixin):
    """
    Writes an AuditLog row for every mutating API request that returns a 2xx status.
    Runs post-response to avoid impacting request handling.
    """

    def process_response(self, request, response):
        method = request.method.upper()
        if method not in METHOD_ACTION_MAP:
            return response

        # Skip non-API or excluded paths
        path = request.path
        if any(path.startswith(skip) for skip in SKIP_URL_PATTERNS):
            return response

        # Only log successful mutations
        if response.status_code not in range(200, 300):
            return response

        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return response

        action_verb = METHOD_ACTION_MAP[method]
        resource_type, resource_id = _extract_resource_info(path, method)

        # Try to parse request body for new_value
        new_value = None
        try:
            body = request.body
            if body:
                new_value = json.loads(body)
                # Scrub sensitive fields
                for sensitive in ('password', 'plaintext_password', 'refresh', 'access'):
                    new_value.pop(sensitive, None)
        except (json.JSONDecodeError, Exception):
            pass

        # Lazy import to avoid circular imports at module load time
        try:
            from apps.audit.models import AuditLog
            AuditLog.objects.create(
                user=user,
                action=f'{action_verb}_{resource_type.upper()}',
                resource_type=resource_type,
                resource_id=resource_id,
                new_value=new_value,
                timestamp=timezone.now(),
                ip_address=_get_client_ip(request),
            )
        except Exception as exc:
            # Never let audit logging break the actual response
            logger.error('AuditLogMiddleware failed: %s', exc)

        return response
