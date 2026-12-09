"""Central product catalogue.

One internal Product record, with:
* SupplierOffer rows — where it can be sourced (AliExpress, Alibaba, direct…)
* Listing rows — where it is sold (Bizzangu Store, eBay, Amazon…), each with its
  own external ID, price and status.
"""
from decimal import Decimal

from django.db import models

from apps.core.choices import SalesChannel
from apps.core.models import TenantModel


class Category(TenantModel):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [models.UniqueConstraint(fields=["client", "slug"], name="uniq_category_slug_per_client")]

    def __str__(self):
        return self.name


class Product(TenantModel):
    class Status(models.TextChoices):
        RESEARCH = "research", "In research"
        APPROVED = "approved", "Approved"
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        DISCONTINUED = "discontinued", "Discontinued"

    sku = models.CharField(max_length=40, help_text="Internal ID, e.g. BIZ-0001")
    name = models.CharField(max_length=255)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    description = models.TextField(blank=True)
    specifications = models.JSONField(default=dict, blank=True)
    image_urls = models.JSONField(default=list, blank=True)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                        help_text="Default proposed selling price")
    currency = models.CharField(max_length=3, default="USD")
    delivery_estimate = models.CharField(max_length=60, blank=True, help_text="e.g. 7–15 business days")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.RESEARCH)
    is_demo = models.BooleanField(default=False, help_text="Demonstration data — excluded from real reports")

    class Meta:
        ordering = ["sku"]
        constraints = [models.UniqueConstraint(fields=["client", "sku"], name="uniq_sku_per_client")]

    def __str__(self):
        return f"{self.sku} · {self.name}"

    @property
    def all_image_urls(self):
        """Uploaded images first, then any external image links."""
        from django.conf import settings as dj

        uploaded = [f"{dj.MEDIA_URL}{img.image.name}" for img in self.images.all()]
        return uploaded + list(self.image_urls or [])

    @property
    def primary_offer(self):
        return self.supplier_offers.filter(is_primary=True).first() or self.supplier_offers.first()

    @property
    def landed_cost(self):
        offer = self.primary_offer
        return offer.landed_cost if offer else None

    @property
    def gross_contribution(self):
        """Selling price minus purchase + shipping, before fees, ads and refunds."""
        cost = self.landed_cost
        if cost is None or self.selling_price is None:
            return None
        return self.selling_price - cost


class SupplierOffer(TenantModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="supplier_offers")
    supplier = models.ForeignKey("suppliers.Supplier", on_delete=models.PROTECT, related_name="offers")
    supplier_product_ref = models.CharField(max_length=120, blank=True, help_text="Supplier's product ID / URL")
    supplier_product_url = models.URLField(blank=True)
    purchase_cost = models.DecimalField(max_digits=12, decimal_places=2)
    shipping_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    currency = models.CharField(max_length=3, default="USD")
    minimum_order_qty = models.PositiveIntegerField(default=1)
    dispatch_days = models.PositiveSmallIntegerField(null=True, blank=True)
    shipping_method = models.CharField(max_length=80, blank=True)
    stock_available = models.IntegerField(null=True, blank=True, help_text="Last known supplier stock")
    is_primary = models.BooleanField(default=False)
    last_checked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-is_primary", "purchase_cost"]
        constraints = [
            models.UniqueConstraint(fields=["product"], condition=models.Q(is_primary=True),
                                    name="one_primary_offer_per_product"),
        ]

    @property
    def landed_cost(self):
        return self.purchase_cost + self.shipping_cost

    def __str__(self):
        return f"{self.product.sku} ← {self.supplier.name}"


class Listing(TenantModel):
    """A product as published on one sales channel."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        ENDED = "ended", "Ended"
        ERROR = "error", "Sync error"

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="listings")
    channel = models.CharField(max_length=20, choices=SalesChannel.choices)
    connection = models.ForeignKey("connect.MarketplaceConnection", null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="listings")
    external_id = models.CharField(max_length=120, blank=True, help_text="eBay item ID, Amazon SKU/ASIN, Woo product ID…")
    title = models.CharField(max_length=255, blank=True, help_text="Channel-specific title; defaults to product name")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    quantity = models.IntegerField(default=0)
    track_stock = models.BooleanField(default=False, help_text="Reduce quantity on each sale and stop selling at zero")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    sync_error = models.TextField(blank=True)

    class Meta:
        ordering = ["product__sku", "channel"]
        constraints = [
            models.UniqueConstraint(fields=["connection", "external_id"],
                                    condition=~models.Q(external_id=""), name="uniq_listing_external_id"),
        ]

    def __str__(self):
        return f"{self.product.sku} on {self.get_channel_display()}"


def product_image_path(instance, filename):
    import os
    import uuid

    ext = os.path.splitext(filename)[1].lower()[:5] or ".jpg"
    return f"products/{instance.product.client_id}/{instance.product_id}/{uuid.uuid4().hex}{ext}"


class ProductImage(TenantModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=product_image_path)
    alt = models.CharField(max_length=200, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
