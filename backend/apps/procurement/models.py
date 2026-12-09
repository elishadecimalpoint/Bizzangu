"""Supplier purchase orders: what Bizzangu buys from each supplier to fulfil a customer order."""
from django.conf import settings
from django.db import models

from apps.core.models import TenantModel


class PurchaseOrder(TenantModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Waiting to be placed automatically"
        MANUAL = "manual", "Place manually"
        NEEDS_REVIEW = "needs_review", "Needs review"
        PLACING = "placing", "Placing…"
        PLACED = "placed", "Placed — awaiting payment confirmation"
        PAID = "paid", "Placed and paid"
        SHIPPED = "shipped", "Shipped by supplier"
        FAILED = "failed", "Failed — retrying"
        CANCELLED = "cancelled", "Cancelled"

    OPEN = {Status.PENDING, Status.MANUAL, Status.NEEDS_REVIEW, Status.FAILED}

    reference = models.CharField(max_length=40, unique=True, help_text="Sent to the supplier as their order number")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="purchase_orders")
    supplier = models.ForeignKey("suppliers.Supplier", null=True, blank=True, on_delete=models.PROTECT, related_name="purchase_orders")
    connection = models.ForeignKey("connect.MarketplaceConnection", null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.PENDING, db_index=True)
    automatic = models.BooleanField(default=False)
    review_reason = models.CharField(max_length=300, blank=True)

    expected_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="From supplier offers at order time")
    quoted_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="Live supplier quote incl. shipping")
    actual_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="What the supplier charged")
    cost_currency = models.CharField(max_length=3, default="USD")
    revenue_allocated = models.DecimalField(max_digits=12, decimal_places=2, default=0,
                                            help_text="Share of what the customer paid (excl. tax and fees)")
    revenue_currency = models.CharField(max_length=3, default="USD")
    logistic_name = models.CharField(max_length=80, blank=True)

    supplier_order_id = models.CharField(max_length=80, blank=True)
    supplier_status = models.CharField(max_length=40, blank=True)
    tracking_number = models.CharField(max_length=120, blank=True)
    carrier = models.CharField(max_length=80, blank=True)
    tracking_url = models.URLField(blank=True)

    attempts = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    placed_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["order", "supplier"], name="one_po_per_order_supplier")]

    def __str__(self):
        return self.reference


class PurchaseOrderLine(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="lines")
    order_item = models.ForeignKey("orders.OrderItem", on_delete=models.CASCADE, related_name="purchase_lines")
    supplier_ref = models.CharField(max_length=120, blank=True)
    supplier_url = models.URLField(max_length=600, blank=True,
                                   help_text="Supplier product page used to place the order by hand. Staff only — never shown to customers.")
    quantity = models.PositiveIntegerField()
    expected_unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)


class PurchaseEvent(models.Model):
    """Timeline of everything that happened to a purchase order."""

    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="events")
    created_at = models.DateTimeField(auto_now_add=True)
    kind = models.CharField(max_length=30)
    message = models.TextField()
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["created_at", "id"]
