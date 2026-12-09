from django.db import models

from apps.core.models import TimeStampedModel


class Payment(TimeStampedModel):
    """One payment attempt for a store order. The order is only marked paid after
    the provider confirms the exact amount and currency server-to-server."""

    class Provider(models.TextChoices):
        PAYSTACK = "paystack", "Paystack"
        SIMULATED = "simulated", "Simulated (no money taken)"

    class Status(models.TextChoices):
        INITIATED = "initiated", "Initiated"
        SUCCESS = "success", "Successful"
        FAILED = "failed", "Failed"
        ABANDONED = "abandoned", "Abandoned"
        MISMATCH = "mismatch", "Amount/currency mismatch — review"

    order = models.ForeignKey("orders.Order", on_delete=models.PROTECT, related_name="payments")
    provider = models.CharField(max_length=12, choices=Provider.choices)
    reference = models.CharField(max_length=80, unique=True)
    amount_minor = models.PositiveBigIntegerField(help_text="Amount in the currency's smallest unit (cents)")
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.INITIATED)
    authorization_url = models.URLField(blank=True)
    provider_transaction_id = models.CharField(max_length=80, blank=True)
    channel = models.CharField(max_length=40, blank=True, help_text="card, bank, mobile_money…")
    verified_at = models.DateTimeField(null=True, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} ({self.get_status_display()})"
