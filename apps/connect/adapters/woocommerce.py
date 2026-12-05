"""WooCommerce — REST API v3.

Connection uses WooCommerce's built-in app authorisation endpoint
(/wc-auth/v1/authorize): the store owner logs in to their own WordPress admin,
approves "Bizzangu", and WooCommerce posts a consumer key/secret to our
callback. Keys never pass through the client's hands or email.
The store must be served over HTTPS.
"""
import base64
import hashlib
import hmac
from datetime import datetime, timezone as dt_tz
from decimal import Decimal
from urllib.parse import urlencode

from django.conf import settings

from apps.orders.models import OrderStatus

from .base import AdapterError, BaseAdapter, NormalizedLine, NormalizedListing, NormalizedOrder

STATUS_MAP = {
    "pending": OrderStatus.PAYMENT_PENDING,
    "on-hold": OrderStatus.PAYMENT_PENDING,
    "failed": OrderStatus.CANCELLED,
    "processing": OrderStatus.PAID,
    "completed": OrderStatus.SHIPPED,
    "cancelled": OrderStatus.CANCELLED,
    "refunded": OrderStatus.REFUNDED,
}


def _dt(value):
    if not value:
        return datetime.now(dt_tz.utc)
    return datetime.fromisoformat(value).replace(tzinfo=dt_tz.utc)


class WooCommerceAdapter(BaseAdapter):
    platform = "woocommerce"
    label = "WooCommerce"
    auth_type = "wc_auth"
    supports_orders = supports_listings = supports_tracking_push = True

    @classmethod
    def authorization_url(cls, state, store_url="", **kwargs):
        if not store_url.startswith("https://"):
            raise AdapterError("Enter the store's full HTTPS address, e.g. https://shop.example.com")
        base = settings.PLATFORM_BASE_URL.rstrip("/")
        q = urlencode({
            "app_name": cls.config().get("app_name", "Bizzangu"),
            "scope": "read_write",
            "user_id": state,  # echoed back in the key POST; unguessable and single-use
            "return_url": f"{base}/api/connect/callback/woocommerce/?state={state}",
            "callback_url": f"{base}/api/connect/woocommerce/keys/",
        })
        return f"{store_url.rstrip('/')}/wc-auth/v1/authorize?{q}"

    @property
    def api(self):
        return f"{self.connection.base_url.rstrip('/')}/wp-json/wc/v3"

    def auth_headers(self):
        raw = f"{self.connection.api_key}:{self.connection.api_secret}".encode()
        return {"Authorization": "Basic " + base64.b64encode(raw).decode()}

    def _pages(self, path, params):
        page = 1
        while True:
            resp = self.request("GET", f"{self.api}/{path}", params={**params, "per_page": 50, "page": page})
            rows = resp.json()
            yield from rows
            if page >= int(resp.headers.get("X-WP-TotalPages", 1)):
                break
            page += 1

    def fetch_orders(self, since):
        params = {"orderby": "modified", "order": "asc"}
        if since:
            params["modified_after"] = since.astimezone(dt_tz.utc).strftime("%Y-%m-%dT%H:%M:%S")
        for o in self._pages("orders", params):
            ship = o.get("shipping") or {}
            bill = o.get("billing") or {}
            status = STATUS_MAP.get(o.get("status"), OrderStatus.PENDING)
            yield NormalizedOrder(
                external_order_id=str(o["id"]), status=status, raw_status=o.get("status", ""),
                currency=o.get("currency", "USD"), total=Decimal(o.get("total") or "0"),
                shipping_charged=Decimal(o.get("shipping_total") or "0"), tax=Decimal(o.get("total_tax") or "0"),
                placed_at=_dt(o.get("date_created_gmt")),
                paid=bool(o.get("date_paid_gmt")) and status not in (OrderStatus.PAYMENT_PENDING, OrderStatus.CANCELLED),
                payment_reference=o.get("transaction_id") or f"woo:{o['id']}",
                customer_name=f"{bill.get('first_name', '')} {bill.get('last_name', '')}".strip(),
                customer_email=bill.get("email", ""), customer_phone=bill.get("phone", ""),
                customer_external_id=str(o.get("customer_id") or ""),
                shipping_address={"line1": ship.get("address_1", ""), "line2": ship.get("address_2", ""),
                                  "city": ship.get("city", ""), "region": ship.get("state", ""),
                                  "postcode": ship.get("postcode", ""), "country": ship.get("country", "")},
                lines=[NormalizedLine(external_line_id=str(li["id"]), title=li.get("name", ""), sku=li.get("sku", ""),
                                      external_item_id=str(li.get("product_id", "")), quantity=int(li.get("quantity", 1)),
                                      unit_price=Decimal(str(li.get("price") or "0")))
                       for li in o.get("line_items", [])],
            )

    def fetch_listings(self):
        for p in self._pages("products", {"status": "any"}):
            stock = p.get("stock_quantity")
            yield NormalizedListing(
                external_id=str(p["id"]), sku=p.get("sku", ""), title=p.get("name", ""),
                price=Decimal(p["price"]) if p.get("price") else None, currency="USD",
                quantity=int(stock) if stock is not None else 0,
                status={"publish": "active", "draft": "draft", "private": "paused"}.get(p.get("status"), "paused"),
            )

    def push_tracking(self, order, shipment):
        # Core WooCommerce has no tracking field; add a customer-visible order note.
        note = f"Your order has shipped with {shipment.carrier or 'our courier'}. Tracking: {shipment.tracking_number}"
        if shipment.tracking_url:
            note += f" — {shipment.tracking_url}"
        self.request("POST", f"{self.api}/orders/{order.external_order_id}/notes",
                     json={"note": note, "customer_note": True})
        self.request("PUT", f"{self.api}/orders/{order.external_order_id}", json={"status": "completed"})
        return "Tracking added to the WooCommerce order and the order marked completed."

    @classmethod
    def verify_webhook(cls, request, connection=None):
        if connection is None or not connection.webhook_secret:
            return False
        sig = request.headers.get("X-WC-Webhook-Signature", "")
        digest = base64.b64encode(hmac.new(connection.webhook_secret.encode(), request.body, hashlib.sha256).digest())
        return hmac.compare_digest(digest.decode(), sig)
