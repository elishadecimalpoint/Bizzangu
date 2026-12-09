from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Enquiry(TimeStampedModel):
    """Service enquiries from the corporate website contact form."""

    class Service(models.TextChoices):
        COMMERCE = "commerce", "E-commerce & dropshipping management"
        SHOPIFY = "shopify", "Shopify management"
        WOOCOMMERCE = "woocommerce", "WooCommerce management"
        MARKETPLACE = "marketplace", "Amazon / eBay management"
        RESEARCH = "research", "Product research"
        SUPPLIERS = "suppliers", "Supplier management & sourcing"
        ORDERS = "orders", "Order management"
        DIGITAL = "digital", "Website & software development"
        ANALYTICS = "analytics", "Analytics & reporting"
        AUTOMATION = "automation", "Business process automation"
        PLATFORM = "platform", "Bizzangu platform subscription"
        OTHER = "other", "Something else"

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        PROPOSAL = "proposal", "Proposal sent"
        WON = "won", "Won — became a client"
        LOST = "lost", "Closed / lost"
        SPAM = "spam", "Spam"

    name = models.CharField(max_length=150)
    email = models.EmailField()
    company = models.CharField(max_length=200, blank=True)
    country = models.CharField(max_length=60, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    service_interest = models.CharField(max_length=16, choices=Service.choices, default=Service.OTHER)
    budget = models.CharField(max_length=60, blank=True)
    message = models.TextField(max_length=5000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    limit_choices_to={"client__isnull": True})
    converted_client = models.ForeignKey("clients.Client", null=True, blank=True, on_delete=models.SET_NULL)
    internal_notes = models.TextField(blank=True)
    source_page = models.CharField(max_length=200, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.name} — {self.get_service_interest_display()}"
