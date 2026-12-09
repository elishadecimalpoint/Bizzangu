from django.contrib import admin

from .models import Client, ServicePackage


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ["code", "business_name", "is_internal", "country", "status", "monthly_fee"]
    list_filter = ["status", "is_internal", "country"]
    search_fields = ["code", "business_name", "email"]
    filter_horizontal = ["assigned_staff"]


admin.site.register(ServicePackage)
