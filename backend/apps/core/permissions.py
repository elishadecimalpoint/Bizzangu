from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.models import Role


class RoleWritePermission(BasePermission):
    """Read access for any authenticated user (data is already tenant-filtered);
    write access only for the roles listed on the view as ``write_roles``.

    Platform admins can always write. ``write_roles`` may include client roles
    when clients are allowed to manage their own records.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            read_roles = getattr(view, "read_roles", None)
            return user.is_platform_admin or read_roles is None or user.role in read_roles
        if user.is_platform_admin:
            return True
        return user.role in set(getattr(view, "write_roles", ()))


class IsPlatformAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_platform_admin)


# Common role groups used by viewsets
CATALOGUE_WRITERS = {Role.STORE_MANAGER, Role.PRODUCT_RESEARCHER, Role.CLIENT_OWNER}
SUPPLIER_WRITERS = {Role.SUPPLIER_COORDINATOR, Role.PRODUCT_RESEARCHER, Role.STORE_MANAGER}
ORDER_WRITERS = {Role.ORDER_OFFICER, Role.STORE_MANAGER, Role.SUPPORT_AGENT}
CONNECTION_MANAGERS = {Role.CLIENT_OWNER, Role.STORE_MANAGER}
