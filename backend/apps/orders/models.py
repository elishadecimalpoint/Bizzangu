from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.choices import SalesChannel
from apps.core.models import TenantModel, TimeStampedModel


class Customer(TenantModel):
    """End customer of a client's store. Belongs to exactly one client."""

    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    country = models.CharField(max_length=2, blank=True)
    address = models.JSONField(default=dict, blank=True, help_text="line1, line2, city, region, postcode, country")
    channel = models.CharField(max_length=20, choices=SalesChannel.choices, default=SalesChannel.MANUAL)
    external_customer_id = models.CharField(max_length=120, blank=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class OrderStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PAYMENT_PENDING = "payment_pending", "Payment pending"
    PAID = "paid", "Paid"
    PROCESSING = "processing", "Processing"
    SUPPLIER_CONFIRMED = "supplier_confirmed", "Supplier confirmed"
    SHIPPED = "shipped", "Shipped"
    IN_TRANSIT = "in_transit", "In transit"
    DELIVERED = "delivered", "Delivered"
    CANCELLED = "cancelled", "Cancelled"
    REFUND_PENDING = "refund_pending", "Refund pending"
    REFUNDED = "refunded", "Refunded"


# Allowed lifecycle moves. Once money is received an order cannot simply be
# cancelled — it must go through refund_pending → refunded.
ALLOWED_TRANSITIONS = {
    OrderStatus.PENDING: {OrderStatus.PAYMENT_PENDING, OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAYMENT_PENDING: {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID: {OrderStatus.PROCESSING, OrderStatus.REFUND_PENDING},
    OrderStatus.PROCESSING: {OrderStatus.SUPPLIER_CONFIRMED, OrderStatus.REFUND_PENDING},
    OrderStatus.SUPPLIER_CONFIRMED: {OrderStatus.SHIPPED, OrderStatus.REFUND_PENDING},
    OrderStatus.SHIPPED: {OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED, OrderStatus.REFUND_PENDING},
    OrderStatus.IN_TRANSIT: {OrderStatus.DELIVERED, OrderStatus.REFUND_PENDING},
    OrderStatus.DELIVERED: {OrderStatus.REFUND_PENDING},
    OrderStatus.REFUND_PENDING: {OrderStatus.REFUNDED},
    OrderStatus.CANCELLED: set(),
    OrderStatus.REFUNDED: set(),
}

PAID_STATUSES = {
    OrderStatus.PAID, OrderStatus.PROCESSING, OrderStatus.SUPPLIER_CONFIRMED, OrderStatus.SHIPPED,
    OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED, OrderStatus.REFUND_PENDING, OrderStatus.REFUNDED,
}


def _new_reference():
    import secrets

    return f"BZ-{timezone.now():%y%m%d}-{secrets.token_hex(3).upper()}"


class Order(TenantModel):
    class PaymentSource(models.TextChoices):
        NONE = "", "Not verified"
        MARKETPLACE = "marketplace", "Collected and confirmed by marketplace"
        GATEWAY = "gateway", "Payment gateway confirmation"
        MANUAL = "manual", "Manually verified by staff"
        DEMO = "demo", "Demonstration — no real payment"

    reference = models.CharField(max_length=30, unique=True, default=_new_reference, editable=False)
    channel = models.CharField(max_length=20, choices=SalesChannel.choices, default=SalesChannel.MANUAL)
    connection = models.ForeignKey("connect.MarketplaceConnection", null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="orders")
    external_order_id = models.CharField(max_length=120, blank=True)
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING, db_index=True)
    currency = models.CharField(max_length=3, default="USD")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    shipping_charged = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    discount_code = models.CharField(max_length=40, blank=True)
    channel_fees = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"),
                                       help_text="Marketplace / gateway fees")
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    refunded_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    payment_reference = models.CharField(max_length=120, blank=True)
    payment_source = models.CharField(max_length=16, choices=PaymentSource.choices, blank=True, default="")
    payment_verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                            on_delete=models.SET_NULL, related_name="+")
    paid_at = models.DateTimeField(null=True, blank=True)
    shipping_address = models.JSONField(default=dict, blank=True)
    placed_at = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True)
    is_demo = models.BooleanField(default=False, help_text="Demonstration data — excluded from real reports")

    class Meta:
        ordering = ["-placed_at"]
        constraints = [
            # Duplicate order prevention for imported orders.
            models.UniqueConstraint(fields=["client", "channel", "external_order_id"],
                                    condition=~models.Q(external_order_id=""), name="uniq_external_order"),
        ]
        indexes = [models.Index(fields=["client", "status"])]

    def __str__(self):
        return self.reference

    def recalculate_totals(self, save=True):
        self.subtotal = sum((i.line_total for i in self.items.all()), Decimal("0"))
        self.total = self.subtotal - self.discount_amount + self.shipping_charged + self.tax
        if save:
            self.save(update_fields=["subtotal", "total", "updated_at"])

    @property
    def total_cost(self):
        return sum((i.line_cost for i in self.items.all()), Decimal("0"))

    @property
    def gross_contribution(self):
        """Revenue after tax pass-through, minus product, shipping and channel costs and refunds."""
        return self.total - self.tax - self.total_cost - self.channel_fees - self.refunded_amount

    @property
    def allowed_next_statuses(self):
        return sorted(ALLOWED_TRANSITIONS.get(self.status, set()))


class OrderItem(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("products.Product", null=True, blank=True, on_delete=models.SET_NULL)
    listing = models.ForeignKey("products.Listing", null=True, blank=True, on_delete=models.SET_NULL)
    supplier_offer = models.ForeignKey("products.SupplierOffer", null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=255)
    external_line_id = models.CharField(max_length=120, blank=True)
    external_sku = models.CharField(max_length=120, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"),
                                    help_text="Supplier purchase cost per unit")
    unit_shipping_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    supplier_order_ref = models.CharField(max_length=120, blank=True, help_text="Order number placed with the supplier")

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    @property
    def line_cost(self):
        return (self.unit_cost + self.unit_shipping_cost) * self.quantity

    def __str__(self):
        return f"{self.quantity} × {self.title}"


class OrderStatusHistory(models.Model):
    """Immutable history of every status change."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    source = models.CharField(max_length=40, default="user", help_text="user, sync:<platform>, system")
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "order status history"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Status history is append-only.")
        super().save(*args, **kwargs)


class Shipment(TenantModel):
    class Status(models.TextChoices):
        AWAITING = "awaiting", "Awaiting dispatch"
        SHIPPED = "shipped", "Shipped"
        IN_TRANSIT = "in_transit", "In transit"
        DELIVERED = "delivered", "Delivered"
        EXCEPTION = "exception", "Exception"
        RETURNED = "returned", "Returned"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="shipments")
    supplier = models.ForeignKey("suppliers.Supplier", null=True, blank=True, on_delete=models.SET_NULL)
    carrier = models.CharField(max_length=80, blank=True)
    tracking_number = models.CharField(max_length=120, blank=True)
    tracking_url = models.URLField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.AWAITING)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    pushed_to_channel_at = models.DateTimeField(null=True, blank=True,
                                                help_text="When tracking was sent back to eBay/Amazon/etc.")
    channel_push_error = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order.reference} · {self.carrier} {self.tracking_number}".strip()
