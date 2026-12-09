"""Bizzangu Connect — per-client marketplace, store and supplier connections.

Each client authorises their own accounts through official OAuth / app
authorisation flows. Tokens are stored encrypted, per connection, and are
never returned by the API.
"""
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.choices import Platform
from apps.core.crypto import EncryptedTextField
from apps.core.models import TenantModel


class MarketplaceConnection(TenantModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Connected"
        EXPIRED = "expired", "Authorisation expired — reconnect"
        ERROR = "error", "Error"
        DISCONNECTED = "disconnected", "Disconnected"

    platform = models.CharField(max_length=16, choices=Platform.choices)
    display_name = models.CharField(max_length=150)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    external_account_id = models.CharField(max_length=150, blank=True,
                                           help_text="eBay user, Amazon selling partner ID, store URL…")
    base_url = models.URLField(blank=True, help_text="Store URL for WooCommerce / Shopify")
    marketplace_ids = models.JSONField(default=list, blank=True)
    scopes = models.JSONField(default=list, blank=True)

    access_token = EncryptedTextField(blank=True, default="")
    refresh_token = EncryptedTextField(blank=True, default="")
    api_key = EncryptedTextField(blank=True, default="")
    api_secret = EncryptedTextField(blank=True, default="")
    webhook_secret = EncryptedTextField(blank=True, default="")
    token_expires_at = models.DateTimeField(null=True, blank=True)
    refresh_expires_at = models.DateTimeField(null=True, blank=True)

    connected_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    connected_at = models.DateTimeField(default=timezone.now)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    orders_synced_until = models.DateTimeField(null=True, blank=True, help_text="High-water mark for order import")
    last_error = models.TextField(blank=True)
    auto_sync = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False)

    # --- Automatic purchasing (supplier connections such as CJ / BigBuy) ---
    auto_order = models.BooleanField(
        default=False,
        help_text="Supplier connections: place and pay supplier orders automatically once a customer has paid. "
                  "Sales connections: send this channel's paid orders to automatic purchasing.")
    is_sandbox = models.BooleanField(default=False, help_text="Use the supplier's test mode where available")
    daily_spend_limit = models.DecimalField(max_digits=12, decimal_places=2, default=300,
                                            help_text="Automatic orders stop for the day once this much has been spent")
    ship_from_country = models.CharField(max_length=2, blank=True, default="CN",
                                         help_text="Warehouse country to ship from (CJ: CN, US, DE…)")
    preferred_logistic = models.CharField(max_length=80, blank=True,
                                          help_text="Preferred shipping method name; empty = cheapest available")
    payment_method = models.CharField(max_length=40, blank=True, default="",
                                      help_text="BigBuy: payment method for orders, e.g. moneybox (wallet)")

    class Meta:
        ordering = ["platform", "display_name"]
        constraints = [
            models.UniqueConstraint(fields=["client", "platform", "external_account_id"],
                                    condition=~models.Q(external_account_id=""), name="uniq_connection_account"),
        ]

    def __str__(self):
        return f"{self.client.code} · {self.get_platform_display()} · {self.display_name}"

    @property
    def token_expired(self):
        return bool(self.token_expires_at and self.token_expires_at <= timezone.now() + timedelta(minutes=2))

    def wipe_credentials(self):
        self.access_token = self.refresh_token = self.api_key = self.api_secret = self.webhook_secret = ""
        self.token_expires_at = self.refresh_expires_at = None


class OAuthState(models.Model):
    """Single-use, short-lived state for an authorisation in progress."""

    TTL = timedelta(minutes=15)

    state = models.CharField(max_length=64, unique=True)
    client = models.ForeignKey("clients.Client", on_delete=models.CASCADE)
    platform = models.CharField(max_length=16, choices=Platform.choices)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    extra = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_valid(self):
        return self.used_at is None and timezone.now() - self.created_at < self.TTL


class SyncRun(models.Model):
    class Kind(models.TextChoices):
        ORDERS = "orders", "Order import"
        LISTINGS = "listings", "Listing import"
        TRACKING = "tracking", "Tracking push"

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        PARTIAL = "partial", "Completed with errors"
        FAILED = "failed", "Failed"

    connection = models.ForeignKey(MarketplaceConnection, on_delete=models.CASCADE, related_name="sync_runs")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)
    triggered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_count = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    skipped_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    message = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]


class IntegrationError(models.Model):
    connection = models.ForeignKey(MarketplaceConnection, on_delete=models.CASCADE, related_name="errors")
    sync_run = models.ForeignKey(SyncRun, null=True, blank=True, on_delete=models.SET_NULL, related_name="errors")
    external_ref = models.CharField(max_length=150, blank=True)
    message = models.TextField()
    payload = models.JSONField(default=dict, blank=True)
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class APIRequestLog(models.Model):
    """Outbound API calls (method, path, status, timing). Never stores tokens or bodies."""

    connection = models.ForeignKey(MarketplaceConnection, null=True, blank=True, on_delete=models.CASCADE,
                                   related_name="api_logs")
    platform = models.CharField(max_length=16, choices=Platform.choices)
    method = models.CharField(max_length=8)
    url = models.CharField(max_length=500)
    status_code = models.PositiveSmallIntegerField(null=True)
    duration_ms = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class WebhookEvent(models.Model):
    platform = models.CharField(max_length=16, choices=Platform.choices)
    connection = models.ForeignKey(MarketplaceConnection, null=True, blank=True, on_delete=models.SET_NULL)
    event_id = models.CharField(max_length=150)
    topic = models.CharField(max_length=100, blank=True)
    signature_valid = models.BooleanField(default=False)
    payload = models.JSONField(default=dict, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-received_at"]
        constraints = [models.UniqueConstraint(fields=["platform", "event_id"], name="uniq_webhook_event")]
