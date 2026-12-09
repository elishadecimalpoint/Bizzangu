from django.contrib import admin

from .models import PurchaseEvent, PurchaseOrder, PurchaseOrderLine


class LineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 0


class EventInline(admin.TabularInline):
    model = PurchaseEvent
    extra = 0
    readonly_fields = ["created_at", "kind", "message", "actor"]


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ["reference", "order", "supplier", "status", "automatic", "quoted_cost", "actual_cost", "cost_currency", "created_at"]
    list_filter = ["status", "automatic", "supplier"]
    search_fields = ["reference", "order__reference", "supplier_order_id"]
    inlines = [LineInline, EventInline]
