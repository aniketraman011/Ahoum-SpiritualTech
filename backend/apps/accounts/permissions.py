from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import UserRole


class IsCreator(BasePermission):
    """Allow access only to authenticated users with the CREATOR role."""

    message = "Creator role is required to perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.CREATOR
        )


class IsCreatorOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.CREATOR
        )


class IsSessionOwner(BasePermission):
    """Object-level check ensuring creators can only modify/delete their own sessions."""

    message = "You can only manage sessions that you created."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.CREATOR
            and obj.creator_id == request.user.id
        )
