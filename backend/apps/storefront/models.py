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


class ShopperAccount(TimeStampedModel):
    """A store customer's login. Separate from staff/client users on purpose:
    shoppers can never reach the operations platform."""

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=200)
    password = models.CharField(max_length=128)
    customer = models.OneToOneField("orders.Customer", on_delete=models.PROTECT, related_name="shopper_account")
    is_active = models.BooleanField(default=True)
    last_login = models.DateTimeField(null=True, blank=True)
    marketing_opt_in = models.BooleanField(default=False)

    def set_password(self, raw):
        from django.contrib.auth.hashers import make_password

        self.password = make_password(raw)

    def check_password(self, raw):
        from django.contrib.auth.hashers import check_password

        return check_password(raw, self.password)

    def __str__(self):
        return self.email


class DiscountCode(TimeStampedModel):
    class Kind(models.TextChoices):
        PERCENT = "percent", "Percentage off"
        FIXED = "fixed", "Fixed amount off"
        FREE_SHIPPING = "free_shipping", "Free shipping"

    client = models.ForeignKey("clients.Client", on_delete=models.CASCADE, related_name="+")
    code = models.CharField(max_length=40, unique=True, help_text="Stored in capitals, e.g. WELCOME10")
    description = models.CharField(max_length=200, blank=True)
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.PERCENT)
    value = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Percent (10 = 10%) or amount")
    min_subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    max_uses = models.PositiveIntegerField(null=True, blank=True, help_text="Leave empty for unlimited")
    uses = models.PositiveIntegerField(default=0)
    once_per_customer = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code


class ShippingZone(TimeStampedModel):
    client = models.ForeignKey("clients.Client", on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=100)
    countries = models.JSONField(default=list, help_text='ISO codes, e.g. ["US"] or ["GB","IE"]. Use ["*"] for everywhere else.')
    rate = models.DecimalField(max_digits=10, decimal_places=2)
    free_over = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    delivery_estimate = models.CharField(max_length=60, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class TaxRate(TimeStampedModel):
    """Sales tax / VAT charged at checkout by destination country. Configure only
    after taking advice on your obligations (e.g. UK VAT, EU IOSS)."""

    client = models.ForeignKey("clients.Client", on_delete=models.CASCADE, related_name="+")
    country = models.CharField(max_length=2)
    name = models.CharField(max_length=40, default="VAT")
    rate = models.DecimalField(max_digits=5, decimal_places=2, help_text="Percent, e.g. 20 for 20%")
    applies_to_shipping = models.BooleanField(default=True)
    registration_number = models.CharField(max_length=60, blank=True, help_text="Shown on receipts, e.g. UK VAT / IOSS number")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["country"]
        constraints = [models.UniqueConstraint(fields=["client", "country"], name="uniq_tax_country_per_client")]

    def __str__(self):
        return f"{self.country} {self.name} {self.rate}%"


class Review(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Awaiting moderation"
        APPROVED = "approved", "Published"
        REJECTED = "rejected", "Rejected"

    product = models.ForeignKey("products.Product", on_delete=models.CASCADE, related_name="reviews")
    shopper = models.ForeignKey(ShopperAccount, on_delete=models.CASCADE, related_name="reviews")
    order = models.ForeignKey("orders.Order", null=True, blank=True, on_delete=models.SET_NULL)
    rating = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=120, blank=True)
    body = models.TextField(max_length=3000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    reply = models.TextField(blank=True, help_text="Public reply from Bizzangu")

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["product", "shopper"], name="one_review_per_product_shopper")]
