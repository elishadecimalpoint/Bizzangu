from django.contrib import admin

from .models import Supplier, SupplierQualityCheck


class QualityCheckInline(admin.TabularInline):
    model = SupplierQualityCheck
    extra = 0


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ["name", "client", "source", "country", "verification_status", "is_active", "is_demo"]
    list_filter = ["source", "verification_status", "client", "is_demo"]
    search_fields = ["name", "external_supplier_id"]
    inlines = [QualityCheckInline]
