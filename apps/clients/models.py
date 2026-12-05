from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class ServicePackage(TimeStampedModel):
    """Agency service packages (Subscription management module)."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    monthly_fee = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Client(TimeStampedModel):
    """A tenant. Every business record belongs to exactly one client.

    Bizzangu's own retail operation (Model B) is itself a client with
    ``is_internal=True`` so its accounting, customers and records stay
    separate from agency clients (Model A), as the blueprint requires.
    """

    class Status(models.TextChoices):
        PROSPECT = "prospect", "Prospect"
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        ENDED = "ended", "Ended"

    code = models.CharField(max_length=20, unique=True, help_text="Client ID, e.g. CL-0001")
    business_name = models.CharField(max_length=200)
    is_internal = models.BooleanField(default=False, help_text="Bizzangu's own stores")
    contact_person = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    country = models.CharField(max_length=2, blank=True, help_text="ISO 3166-1 alpha-2, e.g. US, GB")
    service_package = models.ForeignKey(ServicePackage, null=True, blank=True, on_delete=models.SET_NULL)
    monthly_fee = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    contract_start = models.DateField(null=True, blank=True)
    contract_end = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PROSPECT)
    assigned_staff = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="assigned_clients",
        limit_choices_to={"client__isnull": True},
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["business_name"]

    def __str__(self):
        return f"{self.code} · {self.business_name}"
