from django.contrib import admin

from .models import Customer, Order, OrderItem, OrderStatusHistory, Shipment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class StatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    can_delete = False
    readonly_fields = ["from_status", "to_status", "changed_by", "source", "note", "created_at"]

    def has_add_permission(self, request, obj=None):
        return False


class ShipmentInline(admin.TabularInline):
    model = Shipment
    extra = 0
    fields = ["client", "carrier", "tracking_number", "status", "shipped_at", "delivered_at"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["reference", "client", "channel", "status", "total", "currency", "placed_at", "is_demo"]
    list_filter = ["status", "channel", "client", "is_demo"]
    search_fields = ["reference", "external_order_id", "customer__name"]
    # Status and payment change only through the lifecycle rules (API /transition/).
    readonly_fields = ["reference", "status", "payment_reference", "payment_source", "paid_at", "payment_verified_by"]
    inlines = [OrderItemInline, ShipmentInline, StatusHistoryInline]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["name", "client", "email", "country", "channel", "is_demo"]
    list_filter = ["client", "channel", "is_demo"]
    search_fields = ["name", "email"]


admin.site.register(Shipment)
