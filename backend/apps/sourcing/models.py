"""Sourcing requests and supplier quotations (the Alibaba workflow in the blueprint):
request → search suppliers → record quotes → compare → approve one."""
from django.conf import settings
from django.db import models

from apps.core.models import TenantModel


class SourcingRequest(TenantModel):
    class Status(models.TextChoices):
        OPEN = "open", "Open — searching"
        QUOTING = "quoting", "Collecting quotations"
        NEGOTIATING = "negotiating", "Negotiating"
        APPROVED = "approved", "Supplier approved"
        ORDERED = "ordered", "Purchase placed"
        CANCELLED = "cancelled", "Cancelled"

    title = models.CharField(max_length=200)
    product = models.ForeignKey("products.Product", null=True, blank=True, on_delete=models.SET_NULL)
    specifications = models.TextField(blank=True)
    target_quantity = models.PositiveIntegerField(default=1)
    target_unit_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    destination_country = models.CharField(max_length=2, blank=True)
    needed_by = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    limit_choices_to={"client__isnull": True})
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Quotation(TenantModel):
    request = models.ForeignKey(SourcingRequest, on_delete=models.CASCADE, related_name="quotations")
    supplier = models.ForeignKey("suppliers.Supplier", on_delete=models.PROTECT, related_name="quotations")
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    minimum_order_qty = models.PositiveIntegerField(default=1)
    shipping_estimate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                            help_text="Total shipping for the target quantity")
    lead_time_days = models.PositiveSmallIntegerField(null=True, blank=True)
    sample_available = models.BooleanField(default=False)
    valid_until = models.DateField(null=True, blank=True)
    terms = models.CharField(max_length=200, blank=True, help_text="e.g. 30% deposit, FOB Shenzhen")
    notes = models.TextField(blank=True)
    is_selected = models.BooleanField(default=False)

    class Meta:
        ordering = ["unit_price"]
        constraints = [models.UniqueConstraint(fields=["request"], condition=models.Q(is_selected=True),
                                               name="one_selected_quote_per_request")]

    @property
    def landed_unit_cost(self):
        if self.shipping_estimate is None or not self.request.target_quantity:
            return None
        return (self.unit_price + self.shipping_estimate / self.request.target_quantity).quantize(self.unit_price)
