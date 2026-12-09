import secrets
from decimal import Decimal

from django.db import models

from apps.core.models import TenantModel


class Expense(TenantModel):
    """Operating costs not captured on orders: ads, apps, subscriptions, samples, salaries…"""

    class Category(models.TextChoices):
        ADVERTISING = "advertising", "Advertising"
        SOFTWARE = "software", "Software & apps"
        PLATFORM_FEES = "platform_fees", "Platform / marketplace fees"
        SAMPLES = "samples", "Product samples"
        SHIPPING = "shipping", "Shipping & logistics"
        STAFF = "staff", "Staff & contractors"
        HOSTING = "hosting", "Hosting & domains"
        REFUNDS = "refunds", "Refund losses"
        OTHER = "other", "Other"

    date = models.DateField()
    category = models.CharField(max_length=16, choices=Category.choices)
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    vendor = models.CharField(max_length=150, blank=True)
    order = models.ForeignKey("orders.Order", null=True, blank=True, on_delete=models.SET_NULL)
    receipt_reference = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["-date", "-id"]


def _token():
    return secrets.token_urlsafe(24)


class Invoice(TenantModel):
    """Agency (Model A) invoices to clients: monthly fees, projects, hourly work."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SENT = "sent", "Sent"
        PAID = "paid", "Paid"
        OVERDUE = "overdue", "Overdue"
        VOID = "void", "Void"

    number = models.CharField(max_length=30, unique=True)
    issue_date = models.DateField()
    due_date = models.DateField()
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.DRAFT)
    notes = models.TextField(blank=True)
    paid_at = models.DateField(null=True, blank=True)
    payment_reference = models.CharField(max_length=120, blank=True)
    public_token = models.CharField(max_length=48, unique=True, default=_token, editable=False,
                                    help_text="Secret link that lets the client view and pay this invoice")

    class Meta:
        ordering = ["-issue_date", "-id"]

    def __str__(self):
        return self.number

    @property
    def total(self):
        return sum((l.amount for l in self.lines.all()), Decimal("0"))


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1"))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def amount(self):
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))


class InvoicePayment(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    reference = models.CharField(max_length=80, unique=True)
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=10, default="initiated")  # initiated | success | failed | mismatch
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
