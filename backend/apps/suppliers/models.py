from django.db import models

from apps.core.models import TenantModel


class Supplier(TenantModel):
    class Source(models.TextChoices):
        ALIBABA = "alibaba", "Alibaba.com"
        ALIEXPRESS = "aliexpress", "AliExpress"
        CJ = "cjdropshipping", "CJdropshipping"
        BIGBUY = "bigbuy", "BigBuy"
        DIRECT = "direct", "Direct manufacturer / wholesaler"
        OTHER = "other", "Other"

    class Verification(models.TextChoices):
        UNVERIFIED = "unverified", "Unverified"
        IN_REVIEW = "in_review", "In review"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    name = models.CharField(max_length=200)
    source = models.CharField(max_length=16, choices=Source.choices, default=Source.OTHER)
    connection = models.ForeignKey("connect.MarketplaceConnection", null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="suppliers",
                                   help_text="API connection used to place orders automatically (CJ, BigBuy)")
    store_url = models.URLField(blank=True)
    external_supplier_id = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=2, blank=True, help_text="Country of origin (ISO code)")
    contact_name = models.CharField(max_length=150, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    shipping_methods = models.CharField(max_length=255, blank=True, help_text="Comma-separated, e.g. AliExpress Standard, ePacket")
    typical_dispatch_days = models.PositiveSmallIntegerField(null=True, blank=True)
    verification_status = models.CharField(max_length=16, choices=Verification.choices, default=Verification.UNVERIFIED)
    verification_notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False, help_text="Demonstration data — excluded from real reports")

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["client", "name"], name="uniq_supplier_name_per_client")]

    def __str__(self):
        return self.name


class SupplierQualityCheck(TenantModel):
    """Quality checks and performance notes (blueprint 5: supplier module)."""

    class Result(models.TextChoices):
        PASS = "pass", "Pass"
        MINOR = "minor", "Minor issues"
        FAIL = "fail", "Fail"

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="quality_checks")
    checked_on = models.DateField()
    result = models.CharField(max_length=8, choices=Result.choices)
    on_time_dispatch = models.BooleanField(null=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-checked_on"]
