from django.contrib import admin

from .models import APIRequestLog, IntegrationError, MarketplaceConnection, SyncRun, WebhookEvent


@admin.register(MarketplaceConnection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = ["display_name", "client", "platform", "status", "last_synced_at", "is_demo"]
    list_filter = ["platform", "status", "client"]
    # Credentials are never shown or edited in the admin.
    exclude = ["access_token", "refresh_token", "api_key", "api_secret", "webhook_secret"]
    readonly_fields = ["token_expires_at", "refresh_expires_at", "connected_by", "connected_at", "last_synced_at",
                       "orders_synced_until", "last_error"]


@admin.register(SyncRun)
class SyncRunAdmin(admin.ModelAdmin):
    list_display = ["connection", "kind", "status", "started_at", "created_count", "updated_count", "error_count"]
    list_filter = ["kind", "status"]


admin.site.register(IntegrationError)
admin.site.register(WebhookEvent)
admin.site.register(APIRequestLog)
