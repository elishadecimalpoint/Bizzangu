"""Shopify — OAuth (authorization code) + GraphQL Admin API.

Set up:
1. Create an app in the Shopify Partner Dashboard (or Dev Dashboard).
2. Allowed redirection URL: {PLATFORM_BASE_URL}/api/connect/callback/shopify/
3. Put the API key/secret in .env. Scopes default to read_orders, read_products, read_inventory.
4. Public apps must subscribe to the mandatory privacy webhooks
   (customers/data_request, customers/redact, shop/redact) pointing at
   {PLATFORM_BASE_URL}/api/connect/webhooks/shopify/  — handled in views.py.
5. Customer name/email/address on orders are "protected customer data": request
   access in the Partner Dashboard, otherwise those fields come back empty.

Verify against a development store before going live.
"""
import base64
import hashlib
import hmac
import re
from datetime import datetime, timezone as dt_tz
from decimal import Decimal
from urllib.parse import urlencode, urlsplit

import requests
from django.conf import settings

from apps.orders.models import OrderStatus

from .base import AdapterError, BaseAdapter, NormalizedLine, NormalizedListing, NormalizedOrder, TokenSet

SHOP_RE = re.compile(r"^[a-z0-9][a-z0-9\-]*\.myshopify\.com$")

ORDERS_QUERY = """
query Orders($cursor: String, $query: String) {
  orders(first: 50, after: $cursor, query: $query, sortKey: UPDATED_AT) {
    pageInfo { hasNextPage endCursor }
    nodes {
      id name createdAt cancelledAt displayFinancialStatus displayFulfillmentStatus currencyCode email
      totalPriceSet { shopMoney { amount currencyCode } }
      totalShippingPriceSet { shopMoney { amount } }
      totalTaxSet { shopMoney { amount } }
      customer { id displayName email phone }
      shippingAddress { name address1 address2 city province zip countryCodeV2 phone }
      lineItems(first: 100) {
        nodes { id title sku quantity originalUnitPriceSet { shopMoney { amount } } product { id } }
      }
    }
  }
}
"""

PRODUCTS_QUERY = """
query Products($cursor: String) {
  productVariants(first: 100, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { id sku title price inventoryQuantity product { title status } }
  }
}
"""


def _money(node, key):
    return Decimal(str((((node or {}).get(key) or {}).get("shopMoney") or {}).get("amount") or "0"))


def normalise_shop(url: str) -> str:
    host = urlsplit(url if "://" in url else f"https://{url}").hostname or ""
    host = host.lower()
    if not SHOP_RE.match(host):
        raise AdapterError("Enter the store's myshopify.com address, e.g. your-store.myshopify.com")
    return host


class ShopifyAdapter(BaseAdapter):
    platform = "shopify"
    label = "Shopify"
    auth_type = "oauth2"
    supports_orders = supports_listings = True

    @classmethod
    def is_configured(cls):
        c = cls.config()
        return bool(c.get("api_key") and c.get("api_secret"))

    @classmethod
    def authorization_url(cls, state, store_url="", **kwargs):
        shop = normalise_shop(store_url)
        c = cls.config()
        q = urlencode({"client_id": c["api_key"], "scope": c["scopes"], "state": state,
                       "redirect_uri": f"{settings.PLATFORM_BASE_URL.rstrip('/')}/api/connect/callback/shopify/"})
        return f"https://{shop}/admin/oauth/authorize?{q}"

    @classmethod
    def valid_callback_hmac(cls, params: dict) -> bool:
        received = params.get("hmac", "")
        message = "&".join(f"{k}={v}" for k, v in sorted(params.items()) if k not in ("hmac", "signature"))
        digest = hmac.new(cls.config()["api_secret"].encode(), message.encode(), hashlib.sha256).hexdigest()
        return bool(received) and hmac.compare_digest(digest, received)

    @classmethod
    def exchange_code(cls, params, oauth_state):
        if not cls.valid_callback_hmac(params):
            raise AdapterError("Shopify callback signature is invalid.")
        shop = normalise_shop(params.get("shop", ""))
        if shop != normalise_shop(oauth_state.extra.get("store_url", "")):
            raise AdapterError("Shopify returned a different store than the one you started with.")
        c = cls.config()
        resp = requests.post(f"https://{shop}/admin/oauth/access_token", timeout=30,
                             json={"client_id": c["api_key"], "client_secret": c["api_secret"], "code": params.get("code")})
        if resp.status_code != 200:
            raise AdapterError(f"Shopify token exchange failed ({resp.status_code}).")
        data = resp.json()
        return TokenSet(access_token=data["access_token"], external_account_id=shop, display_name=shop,
                        extra={"scope": data.get("scope", ""), "base_url": f"https://{shop}"})

    def auth_headers(self):
        return {"X-Shopify-Access-Token": self.connection.access_token, "Content-Type": "application/json"}

    def graphql(self, query, variables):
        shop = self.connection.external_account_id
        url = f"https://{shop}/admin/api/{self.config()['api_version']}/graphql.json"
        body = self.request("POST", url, json={"query": query, "variables": variables}).json()
        if body.get("errors"):
            raise AdapterError(f"Shopify GraphQL error: {str(body['errors'])[:300]}")
        return body["data"]

    def _status(self, o):
        if o.get("cancelledAt"):
            return OrderStatus.CANCELLED
        fin = (o.get("displayFinancialStatus") or "").upper()
        ful = (o.get("displayFulfillmentStatus") or "").upper()
        if fin == "REFUNDED":
            return OrderStatus.REFUNDED
        if fin in ("PENDING", "AUTHORIZED", "EXPIRED", "VOIDED"):
            return OrderStatus.PAYMENT_PENDING
        if ful == "FULFILLED":
            return OrderStatus.SHIPPED
        if ful in ("PARTIALLY_FULFILLED", "IN_PROGRESS"):
            return OrderStatus.PROCESSING
        return OrderStatus.PAID

    def fetch_orders(self, since):
        cursor = None
        q = f"updated_at:>'{since.astimezone(dt_tz.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}'" if since else None
        while True:
            data = self.graphql(ORDERS_QUERY, {"cursor": cursor, "query": q})["orders"]
            for o in data["nodes"]:
                addr = o.get("shippingAddress") or {}
                cust = o.get("customer") or {}
                status = self._status(o)
                yield NormalizedOrder(
                    external_order_id=o["id"].rsplit("/", 1)[-1], status=status,
                    raw_status=f"{o.get('displayFinancialStatus')}/{o.get('displayFulfillmentStatus')}",
                    currency=o.get("currencyCode", "USD"), total=_money(o, "totalPriceSet"),
                    shipping_charged=_money(o, "totalShippingPriceSet"), tax=_money(o, "totalTaxSet"),
                    placed_at=datetime.fromisoformat(o["createdAt"].replace("Z", "+00:00")),
                    paid=status not in (OrderStatus.PAYMENT_PENDING, OrderStatus.CANCELLED),
                    payment_reference=f"shopify:{o.get('name')}",
                    customer_name=cust.get("displayName") or addr.get("name", ""),
                    customer_email=cust.get("email") or o.get("email") or "", customer_phone=cust.get("phone") or "",
                    customer_external_id=(cust.get("id") or "").rsplit("/", 1)[-1],
                    shipping_address={"line1": addr.get("address1") or "", "line2": addr.get("address2") or "",
                                      "city": addr.get("city") or "", "region": addr.get("province") or "",
                                      "postcode": addr.get("zip") or "", "country": addr.get("countryCodeV2") or ""},
                    lines=[NormalizedLine(external_line_id=li["id"].rsplit("/", 1)[-1], title=li.get("title", ""),
                                          sku=li.get("sku") or "", quantity=int(li.get("quantity", 1)),
                                          external_item_id=((li.get("product") or {}).get("id") or "").rsplit("/", 1)[-1],
                                          unit_price=_money(li, "originalUnitPriceSet"))
                           for li in o["lineItems"]["nodes"]],
                )
            if not data["pageInfo"]["hasNextPage"]:
                break
            cursor = data["pageInfo"]["endCursor"]

    def fetch_listings(self):
        cursor = None
        while True:
            data = self.graphql(PRODUCTS_QUERY, {"cursor": cursor})["productVariants"]
            for v in data["nodes"]:
                product = v.get("product") or {}
                title = product.get("title", "")
                if v.get("title") and v["title"] != "Default Title":
                    title = f"{title} — {v['title']}"
                yield NormalizedListing(
                    external_id=v["id"].rsplit("/", 1)[-1], sku=v.get("sku") or "", title=title,
                    price=Decimal(str(v["price"])) if v.get("price") else None, currency="USD",
                    quantity=int(v.get("inventoryQuantity") or 0),
                    status={"ACTIVE": "active", "DRAFT": "draft", "ARCHIVED": "ended"}.get(product.get("status"), "paused"))
            if not data["pageInfo"]["hasNextPage"]:
                break
            cursor = data["pageInfo"]["endCursor"]

    @classmethod
    def verify_webhook(cls, request, connection=None):
        secret = cls.config().get("api_secret", "")
        sig = request.headers.get("X-Shopify-Hmac-Sha256", "")
        if not secret or not sig:
            return False
        digest = base64.b64encode(hmac.new(secret.encode(), request.body, hashlib.sha256).digest()).decode()
        return hmac.compare_digest(digest, sig)
