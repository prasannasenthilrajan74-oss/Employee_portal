"""
Role-based permission classes for DRF views.
Role is stored on the User model and passed in the JWT payload.
"""
from rest_framework.permissions import BasePermission
from apps.users.models import UserRole


class IsITAdmin(BasePermission):
    """Allow only users with IT_ADMIN role."""
    message = 'Only IT Administrators can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.IT_ADMIN
        )


class IsHOD(BasePermission):
    """Allow only users with HOD role."""
    message = 'Only Heads of Department can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.HOD
        )


class IsITHelp(BasePermission):
    """Allow only users with IT_HELP role."""
    message = 'Only IT Help staff can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.IT_HELP
        )


class IsEndUser(BasePermission):
    """Allow only END_USER role."""
    message = 'Only End Users can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.END_USER
        )


class IsITAdminOrITHelp(BasePermission):
    """Allow IT_ADMIN or IT_HELP."""
    message = 'Only IT Admin or IT Help staff can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in (UserRole.IT_ADMIN, UserRole.IT_HELP)
        )


class IsITAdminOrHOD(BasePermission):
    """Allow IT_ADMIN or HOD."""
    message = 'Only IT Admin or Head of Department can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in (UserRole.IT_ADMIN, UserRole.HOD)
        )

