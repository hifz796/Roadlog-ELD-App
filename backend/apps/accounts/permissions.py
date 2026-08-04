from rest_framework.permissions import BasePermission


class IsDriver(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "driver")


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "admin")


class IsAdminOrOwner(BasePermission):
    """Admins can access anything; drivers can only access their own objects."""

    def has_object_permission(self, request, view, obj):
        if request.user.role == "admin":
            return True
        owner_id = getattr(obj, "driver_id", None) or getattr(obj, "user_id", None)
        return owner_id == request.user.id
