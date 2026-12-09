from django.contrib import admin

from .models import Quotation, SourcingRequest


class QuotationInline(admin.TabularInline):
    model = Quotation
    extra = 0


@admin.register(SourcingRequest)
class SourcingRequestAdmin(admin.ModelAdmin):
    list_display = ["title", "client", "target_quantity", "status", "assigned_to", "created_at"]
    list_filter = ["status", "client"]
    inlines = [QuotationInline]
