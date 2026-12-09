"""Adapter contract. Each platform adapter turns its API into these shapes so the
rest of Bizzangu never contains platform-specific logic."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Iterator
from urllib.parse import urlsplit

import requests
from django.utils import timezone

logger = logging.getLogger("bizzangu")


class AdapterError(Exception):
    pass


class NotSupported(AdapterError):
    pass


class AuthorisationExpired(AdapterError):
    pass


@dataclass
class TokenSet:
    access_token: str = ""
    refresh_token: str = ""
    expires_in: int | None = None
    refresh_expires_in: int | None = None
    external_account_id: str = ""
    display_name: str = ""
    extra: dict = field(default_factory=dict)


@dataclass
class NormalizedLine:
    external_line_id: str
    title: str
    quantity: int
    unit_price: Decimal
    sku: str = ""
    external_item_id: str = ""


@dataclass
class NormalizedOrder:
    external_order_id: str
    status: str  # a Bizzangu OrderStatus value
    currency: str
    total: Decimal
    placed_at: datetime
    lines: list[NormalizedLine]
    shipping_charged: Decimal = Decimal("0")
    tax: Decimal = Decimal("0")
    channel_fees: Decimal = Decimal("0")
    paid: bool = False
    payment_reference: str = ""
    customer_name: str = ""
    customer_email: str = ""
    customer_phone: str = ""
    customer_external_id: str = ""
    shipping_address: dict = field(default_factory=dict)
    raw_status: str = ""


@dataclass
class NormalizedListing:
    external_id: str
    sku: str
    title: str
    price: Decimal | None
    currency: str
    quantity: int
    status: str  # Listing.Status value


class BaseAdapter:
    platform: str = ""
    label: str = ""
    # "oauth2"  – redirect to platform consent screen
    # "wc_auth" – WooCommerce key-generation flow
    # "instant" – no external auth (demo)
    # "unavailable" – not implemented / needs programme approval
    auth_type: str = "unavailable"
    unavailable_reason: str = ""
    supports_orders = False
    supports_listings = False
    supports_tracking_push = False
    timeout = 30
    max_retries = 3

    def __init__(self, connection=None):
        self.connection = connection

    # ---------- configuration ----------
    @classmethod
    def config(cls) -> dict:
        from django.conf import settings

        return settings.MARKETPLACES.get(cls.platform, {})

    @classmethod
    def is_configured(cls) -> bool:
        return True

    # ---------- authorisation ----------
    @classmethod
    def authorization_url(cls, state: str, **kwargs) -> str:
        raise NotSupported(cls.unavailable_reason or f"{cls.label} authorisation is not available yet.")

    @classmethod
    def exchange_code(cls, params: dict, oauth_state) -> TokenSet:
        raise NotSupported(f"{cls.label} does not use an authorisation code.")

    def refresh(self) -> TokenSet:
        raise AuthorisationExpired(f"{self.label} authorisation has expired; ask the client to reconnect.")

    def ensure_token(self):
        conn = self.connection
        if conn and conn.token_expired:
            if not conn.refresh_token:
                raise AuthorisationExpired("Access token expired and no refresh token is stored.")
            tokens = self.refresh()
            conn.access_token = tokens.access_token
            if tokens.refresh_token:
                conn.refresh_token = tokens.refresh_token
            if tokens.expires_in:
                conn.token_expires_at = timezone.now() + timedelta(seconds=tokens.expires_in)
            conn.save(update_fields=["access_token", "refresh_token", "token_expires_at", "updated_at"])

    # ---------- data ----------
    def fetch_orders(self, since: datetime | None) -> Iterator[NormalizedOrder]:
        raise NotSupported(f"Order import from {self.label} is not available.")

    def fetch_listings(self) -> Iterator[NormalizedListing]:
        raise NotSupported(f"Listing import from {self.label} is not available.")

    def push_tracking(self, order, shipment) -> str:
        raise NotSupported(f"Sending tracking to {self.label} is not available.")

    # ---------- webhooks ----------
    @classmethod
    def verify_webhook(cls, request, connection=None) -> bool:
        return False

    # ---------- HTTP ----------
    def request(self, method, url, *, auth_headers=True, **kwargs) -> requests.Response:
        """HTTP call with logging, rate-limit back-off and retries on 5xx."""
        from ..models import APIRequestLog

        headers = kwargs.pop("headers", {}) or {}
        if auth_headers:
            self.ensure_token()
            headers.update(self.auth_headers())
        parts = urlsplit(url)
        safe_url = f"{parts.scheme}://{parts.netloc}{parts.path}"[:500]  # drop query (may hold IDs/filters)
        attempt = 0
        while True:
            attempt += 1
            started = time.monotonic()
            error = ""
            resp = None
            try:
                resp = requests.request(method, url, headers=headers, timeout=self.timeout, **kwargs)
            except requests.RequestException as exc:
                error = str(exc)[:255]
            APIRequestLog.objects.create(
                connection=self.connection, platform=self.platform, method=method, url=safe_url,
                status_code=getattr(resp, "status_code", None),
                duration_ms=int((time.monotonic() - started) * 1000), error=error,
            )
            if resp is None:
                if attempt >= self.max_retries:
                    raise AdapterError(f"{self.label} request failed: {error}")
                time.sleep(2 ** attempt)
                continue
            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt >= self.max_retries:
                    raise AdapterError(f"{self.label} returned {resp.status_code} after {attempt} attempts.")
                retry_after = resp.headers.get("Retry-After")
                time.sleep(min(int(retry_after), 60) if retry_after and retry_after.isdigit() else 2 ** attempt)
                continue
            if resp.status_code == 401:
                raise AuthorisationExpired(f"{self.label} rejected the stored authorisation (401).")
            if resp.status_code >= 400:
                raise AdapterError(f"{self.label} returned {resp.status_code}: {resp.text[:300]}")
            return resp

    def auth_headers(self) -> dict:
        return {}
