from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Read-only: audit entries can be viewed and filtered, never changed."""

    list_display = ["created_at", "actor", "action", "client", "summary", "ip_address"]
    list_filter = ["action", "client"]
    search_fields = ["summary", "object_id", "actor__username"]
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
