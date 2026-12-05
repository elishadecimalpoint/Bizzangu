from django.contrib import admin

from .models import Category, Listing, Product, SupplierOffer


class SupplierOfferInline(admin.TabularInline):
    model = SupplierOffer
    extra = 0
    fields = ["client", "supplier", "supplier_product_ref", "purchase_cost", "shipping_cost", "currency", "is_primary"]


class ListingInline(admin.TabularInline):
    model = Listing
    extra = 0
    fields = ["client", "channel", "connection", "external_id", "price", "currency", "quantity", "status"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["sku", "name", "client", "category", "selling_price", "status", "is_demo"]
    list_filter = ["status", "client", "is_demo"]
    search_fields = ["sku", "name"]
    inlines = [SupplierOfferInline, ListingInline]


admin.site.register(Category)
admin.site.register(Listing)
