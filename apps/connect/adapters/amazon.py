"""Amazon — Selling Partner API (SP-API) with Login with Amazon (LWA) tokens.

Set up:
1. A Professional selling account, then register as an SP-API developer in
   Seller Central (Partner Network → Develop apps). Public apps serving other
   sellers need the public-developer registration and Amazon's review.
2. Create the app; set the OAuth login URI and redirect URI to
   {PLATFORM_BASE_URL}/api/connect/callback/amazon/
3. Put the app ID and LWA client ID/secret in .env. Keep AMAZON_DRAFT_APP=true
   until the app is published (adds version=beta to the consent URL).

Buyer name/address are restricted data (PII) and need a Restricted Data Token
plus Amazon's approval; this adapter does not request them.
Verify every endpoint against SP-API's sandbox before going live.
"""
from datetime import datetime, timezone as dt_tz
from decimal import Decimal
from urllib.parse import urlencode

import requests

from apps.orders.models import OrderStatus

from .base import AdapterError, AuthorisationExpired, BaseAdapter, NormalizedLine, NormalizedOrder, TokenSet

LWA_TOKEN_URL = "https://api.amazon.com/auth/o2/token"


def _money(m):
    return Decimal(str((m or {}).get("Amount", "0")))


class AmazonAdapter(BaseAdapter):
    platform = "amazon"
    label = "Amazon"
    auth_type = "oauth2"
    supports_orders = supports_tracking_push = True

    STATUS_MAP = {
        "Pending": OrderStatus.PAYMENT_PENDING,
        "PendingAvailability": OrderStatus.PAYMENT_PENDING,
        "Unshipped": OrderStatus.PAID,
        "PartiallyShipped": OrderStatus.PROCESSING,
        "Shipped": OrderStatus.SHIPPED,
        "InvoiceUnconfirmed": OrderStatus.SHIPPED,
        "Canceled": OrderStatus.CANCELLED,
        "Unfulfillable": OrderStatus.CANCELLED,
    }

    @classmethod
    def is_configured(cls):
        c = cls.config()
        return bool(c.get("application_id") and c.get("client_id") and c.get("client_secret"))

    @classmethod
    def authorization_url(cls, state, **kwargs):
        c = cls.config()
        q = {"application_id": c["application_id"], "state": state}
        if c.get("draft_app"):
            q["version"] = "beta"
        return f"{c['seller_central_url']}/apps/authorize/consent?{urlencode(q)}"

    @classmethod
    def exchange_code(cls, params, oauth_state):
        code = params.get("spapi_oauth_code")
        if not code:
            raise AdapterError("Amazon did not return an authorisation code (the seller may have declined).")
        c = cls.config()
        resp = requests.post(LWA_TOKEN_URL, timeout=30, data={
            "grant_type": "authorization_code", "code": code,
            "client_id": c["client_id"], "client_secret": c["client_secret"]})
        if resp.status_code != 200:
            raise AdapterError(f"Amazon token exchange failed ({resp.status_code}): {resp.text[:200]}")
        data = resp.json()
        partner = params.get("selling_partner_id", "")
        return TokenSet(access_token=data["access_token"], refresh_token=data["refresh_token"],
                        expires_in=data.get("expires_in"), external_account_id=partner,
                        display_name=f"Amazon seller {partner}".strip())

    def refresh(self):
        c = self.config()
        resp = requests.post(LWA_TOKEN_URL, timeout=30, data={
            "grant_type": "refresh_token", "refresh_token": self.connection.refresh_token,
            "client_id": c["client_id"], "client_secret": c["client_secret"]})
        if resp.status_code != 200:
            raise AuthorisationExpired(f"Amazon LWA refresh failed ({resp.status_code}); the seller must re-authorise.")
        data = resp.json()
        return TokenSet(access_token=data["access_token"], expires_in=data.get("expires_in"))

    def auth_headers(self):
        return {"x-amz-access-token": self.connection.access_token, "Accept": "application/json"}

    @property
    def endpoint(self):
        return self.config()["api_endpoint"]

    def _marketplaces(self):
        return self.connection.marketplace_ids or self.config()["marketplace_ids"]

    def fetch_orders(self, since):
        since = since or datetime(2000, 1, 1, tzinfo=dt_tz.utc)
        params = {"MarketplaceIds": ",".join(self._marketplaces()),
                  "LastUpdatedAfter": since.astimezone(dt_tz.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        while True:
            payload = self.request("GET", f"{self.endpoint}/orders/v0/orders", params=params).json().get("payload", {})
            for o in payload.get("Orders", []):
                oid = o["AmazonOrderId"]
                items = self.request("GET", f"{self.endpoint}/orders/v0/orders/{oid}/orderItems").json() \
                    .get("payload", {}).get("OrderItems", [])
                status = self.STATUS_MAP.get(o.get("OrderStatus"), OrderStatus.PENDING)
                lines = []
                for it in items:
                    qty = int(it.get("QuantityOrdered", 1)) or 1
                    lines.append(NormalizedLine(external_line_id=it["OrderItemId"], title=it.get("Title", ""),
                                                sku=it.get("SellerSKU", ""), external_item_id=it.get("ASIN", ""),
                                                quantity=qty, unit_price=_money(it.get("ItemPrice")) / qty))
                yield NormalizedOrder(
                    external_order_id=oid, status=status, raw_status=o.get("OrderStatus", ""),
                    currency=(o.get("OrderTotal") or {}).get("CurrencyCode", "USD"), total=_money(o.get("OrderTotal")),
                    placed_at=datetime.fromisoformat(o["PurchaseDate"].replace("Z", "+00:00")),
                    paid=status not in (OrderStatus.PAYMENT_PENDING, OrderStatus.PENDING, OrderStatus.CANCELLED),
                    payment_reference=f"amazon:{oid}", lines=lines,
                    shipping_address={"country": (o.get("ShippingAddress") or {}).get("CountryCode", "")},
                )
            token = payload.get("NextToken")
            if not token:
                break
            params = {"MarketplaceIds": params["MarketplaceIds"], "NextToken": token}

    def push_tracking(self, order, shipment):
        """Merchant-fulfilled (MFN) orders only; FBA orders are shipped by Amazon."""
        body = {
            "marketplaceId": self._marketplaces()[0],
            "packageDetail": {
                "packageReferenceId": str(shipment.pk),
                "carrierCode": shipment.carrier or "Other",
                "trackingNumber": shipment.tracking_number,
                "shipDate": (shipment.shipped_at or datetime.now(dt_tz.utc)).astimezone(dt_tz.utc)
                            .strftime("%Y-%m-%dT%H:%M:%SZ"),
                "orderItems": [{"orderItemId": i.external_line_id, "quantity": i.quantity}
                               for i in order.items.all() if i.external_line_id],
            },
        }
        self.request("POST", f"{self.endpoint}/orders/v0/orders/{order.external_order_id}/shipmentConfirmation",
                     json=body, headers={"Content-Type": "application/json"})
        return "Shipment confirmed on Amazon."
