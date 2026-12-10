"""eBay — OAuth 2.0 authorisation-code grant, Sell Fulfillment and Inventory APIs.

Set up:
1. Create a keyset at developer.ebay.com (start with Sandbox).
2. Under User Tokens, create a RuName whose "auth accepted URL" is
   {PLATFORM_BASE_URL}/api/connect/callback/ebay/
3. Put the client ID, secret and RuName in .env.
4. Production keysets also require the Marketplace Account Deletion endpoint:
   {PLATFORM_BASE_URL}/api/connect/webhooks/ebay/  (handled in views.py).

Verify every endpoint against the sandbox before going live.
"""
import base64
import hashlib
import json
import logging
from datetime import datetime, timezone as dt_tz
from decimal import Decimal
from urllib.parse import urlencode

import requests
from django.core.cache import cache

from apps.orders.models import OrderStatus

from .base import AdapterError, BaseAdapter, NormalizedLine, NormalizedListing, NormalizedOrder, TokenSet

HOSTS = {
    "sandbox": {"auth": "https://auth.sandbox.ebay.com", "api": "https://api.sandbox.ebay.com"},
    "production": {"auth": "https://auth.ebay.com", "api": "https://api.ebay.com"},
}


def _dec(amount):
    return Decimal(str((amount or {}).get("value", "0")))


def _parse_dt(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else datetime.now(dt_tz.utc)


class EbayAdapter(BaseAdapter):
    platform = "ebay"
    label = "eBay"
    auth_type = "oauth2"
    supports_orders = supports_listings = supports_tracking_push = True

    @classmethod
    def hosts(cls):
        return HOSTS[cls.config().get("environment", "sandbox")]

    @classmethod
    def is_configured(cls):
        c = cls.config()
        return bool(c.get("client_id") and c.get("client_secret") and c.get("ru_name"))

    @classmethod
    def _basic(cls):
        c = cls.config()
        raw = f"{c['client_id']}:{c['client_secret']}".encode()
        return {"Authorization": "Basic " + base64.b64encode(raw).decode(),
                "Content-Type": "application/x-www-form-urlencoded"}

    @classmethod
    def authorization_url(cls, state, **kwargs):
        c = cls.config()
        query = urlencode({"client_id": c["client_id"], "redirect_uri": c["ru_name"], "response_type": "code",
                           "scope": " ".join(c["scopes"]), "state": state})
        return f"{cls.hosts()['auth']}/oauth2/authorize?{query}"

    @classmethod
    def exchange_code(cls, params, oauth_state):
        code = params.get("code")
        if not code:
            raise AdapterError("eBay did not return an authorisation code (the seller may have declined).")
        resp = requests.post(f"{cls.hosts()['api']}/identity/v1/oauth2/token", headers=cls._basic(), timeout=30,
                             data={"grant_type": "authorization_code", "code": code,
                                   "redirect_uri": cls.config()["ru_name"]})
        if resp.status_code != 200:
            raise AdapterError(f"eBay token exchange failed ({resp.status_code}): {resp.text[:200]}")
        data = resp.json()
        tokens = TokenSet(access_token=data["access_token"], refresh_token=data.get("refresh_token", ""),
                          expires_in=data.get("expires_in"), refresh_expires_in=data.get("refresh_token_expires_in"))
        # Identify the seller account (Commerce Identity API).
        try:
            who = requests.get(f"{cls.hosts()['api'].replace('api.', 'apiz.')}/commerce/identity/v1/user/",
                               headers={"Authorization": f"Bearer {tokens.access_token}"}, timeout=30)
            if who.ok:
                info = who.json()
                tokens.external_account_id = info.get("userId") or info.get("username", "")
                tokens.display_name = info.get("username", "")
        except requests.RequestException:
            pass
        return tokens

    def refresh(self):
        c = self.config()
        resp = requests.post(f"{self.hosts()['api']}/identity/v1/oauth2/token", headers=self._basic(), timeout=30,
                             data={"grant_type": "refresh_token", "refresh_token": self.connection.refresh_token,
                                   "scope": " ".join(c["scopes"])})
        if resp.status_code != 200:
            from .base import AuthorisationExpired

            raise AuthorisationExpired(f"eBay refresh failed ({resp.status_code}); the seller must reconnect.")
        data = resp.json()
        return TokenSet(access_token=data["access_token"], expires_in=data.get("expires_in"))

    def auth_headers(self):
        return {"Authorization": f"Bearer {self.connection.access_token}", "Accept": "application/json"}

    # ---- orders ----
    STATUS_MAP = {"NOT_STARTED": OrderStatus.PAID, "IN_PROGRESS": OrderStatus.PROCESSING,
                  "FULFILLED": OrderStatus.SHIPPED}

    def _map_status(self, o):
        if o.get("cancelStatus", {}).get("cancelState") == "CANCELED":
            return OrderStatus.CANCELLED
        pay = o.get("orderPaymentStatus")
        if pay in ("FULLY_REFUNDED",):
            return OrderStatus.REFUNDED
        if pay not in ("PAID", "PARTIALLY_REFUNDED"):
            return OrderStatus.PAYMENT_PENDING
        return self.STATUS_MAP.get(o.get("orderFulfillmentStatus"), OrderStatus.PAID)

    def fetch_orders(self, since):
        url = f"{self.hosts()['api']}/sell/fulfillment/v1/order"
        params = {"limit": 50}
        if since:
            params["filter"] = f"lastmodifieddate:[{since.astimezone(dt_tz.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')}..]"
        while url:
            data = self.request("GET", url, params=params).json()
            for o in data.get("orders", []):
                ship_to = ((o.get("fulfillmentStartInstructions") or [{}])[0].get("shippingStep") or {}).get("shipTo", {})
                addr = ship_to.get("contactAddress", {})
                summary = o.get("pricingSummary", {})
                status = self._map_status(o)
                yield NormalizedOrder(
                    external_order_id=o["orderId"], status=status, raw_status=o.get("orderFulfillmentStatus", ""),
                    currency=summary.get("total", {}).get("currency", "USD"), total=_dec(summary.get("total")),
                    shipping_charged=_dec(summary.get("deliveryCost")), tax=_dec(summary.get("tax")),
                    channel_fees=_dec(o.get("totalMarketplaceFee")),
                    placed_at=_parse_dt(o.get("creationDate")), paid=status not in (OrderStatus.PAYMENT_PENDING,),
                    payment_reference=f"ebay:{o['orderId']}",
                    customer_name=ship_to.get("fullName", ""), customer_email=ship_to.get("email", ""),
                    customer_phone=(ship_to.get("primaryPhone") or {}).get("phoneNumber", ""),
                    customer_external_id=(o.get("buyer") or {}).get("username", ""),
                    shipping_address={"line1": addr.get("addressLine1", ""), "line2": addr.get("addressLine2", ""),
                                      "city": addr.get("city", ""), "region": addr.get("stateOrProvince", ""),
                                      "postcode": addr.get("postalCode", ""), "country": addr.get("countryCode", "")},
                    lines=[NormalizedLine(external_line_id=li["lineItemId"], title=li.get("title", ""),
                                          sku=li.get("sku", ""), external_item_id=li.get("legacyItemId", ""),
                                          quantity=int(li.get("quantity", 1)),
                                          unit_price=_dec(li.get("lineItemCost")) / max(int(li.get("quantity", 1)), 1))
                           for li in o.get("lineItems", [])],
                )
            url, params = data.get("next"), None

    # ---- listings ----
    def fetch_listings(self):
        url = f"{self.hosts()['api']}/sell/inventory/v1/inventory_item"
        params = {"limit": 100}
        while url:
            data = self.request("GET", url, params=params).json()
            for item in data.get("inventoryItems", []):
                qty = ((item.get("availability") or {}).get("shipToLocationAvailability") or {}).get("quantity", 0)
                yield NormalizedListing(external_id=item["sku"], sku=item["sku"],
                                        title=(item.get("product") or {}).get("title", item["sku"]),
                                        price=None, currency="USD", quantity=int(qty or 0),
                                        status="active" if qty else "paused")
            url, params = data.get("next"), None

    # ---- tracking ----
    def push_tracking(self, order, shipment):
        body = {
            "lineItems": [{"lineItemId": i.external_line_id, "quantity": i.quantity}
                          for i in order.items.all() if i.external_line_id],
            "shippedDate": (shipment.shipped_at or datetime.now(dt_tz.utc)).astimezone(dt_tz.utc)
                           .strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "shippingCarrierCode": shipment.carrier,
            "trackingNumber": shipment.tracking_number,
        }
        url = f"{self.hosts()['api']}/sell/fulfillment/v1/order/{order.external_order_id}/shipping_fulfillment"
        self.request("POST", url, json=body, headers={"Content-Type": "application/json"})
        return "Tracking sent to eBay."

    # ---- account deletion notifications ----
    @classmethod
    def challenge_response(cls, challenge_code: str, endpoint_url: str) -> str:
        token = cls.config().get("verification_token", "")
        return hashlib.sha256((challenge_code + token + endpoint_url).encode()).hexdigest()

    # ---- notification signatures ----
    @classmethod
    def _app_token(cls) -> str:
        token = cache.get("ebay-app-token")
        if token:
            return token
        resp = requests.post(f"{cls.hosts()['api']}/identity/v1/oauth2/token", headers=cls._basic(), timeout=20,
                             data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"})
        resp.raise_for_status()
        data = resp.json()
        cache.set("ebay-app-token", data["access_token"], max(60, int(data.get("expires_in", 7200)) - 300))
        return data["access_token"]

    @classmethod
    def _public_key(cls, kid: str) -> str:
        pem = cache.get(f"ebay-pubkey:{kid}")
        if pem:
            return pem
        resp = requests.get(f"{cls.hosts()['api']}/commerce/notification/v1/public_key/{kid}",
                            headers={"Authorization": f"Bearer {cls._app_token()}"}, timeout=20)
        resp.raise_for_status()
        pem = resp.json()["key"]
        begin, end = "-----BEGIN PUBLIC KEY-----", "-----END PUBLIC KEY-----"
        if begin in pem and "\n" not in pem:  # eBay may send the key on one line
            pem = pem.replace(begin, begin + "\n").replace(end, "\n" + end)
        cache.set(f"ebay-pubkey:{kid}", pem, 3600)
        return pem

    @classmethod
    def verify_webhook(cls, request, connection=None) -> bool:
        """eBay signs each notification (X-EBAY-SIGNATURE) with an ECDSA key we fetch by its id."""
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec

        header = request.headers.get("X-EBAY-SIGNATURE", "")
        if not header or not cls.is_configured():
            return False
        try:
            info = json.loads(base64.b64decode(header))
            key = serialization.load_pem_public_key(cls._public_key(info["kid"]).encode())
            key.verify(base64.b64decode(info["signature"]), request.body, ec.ECDSA(hashes.SHA1()))
            return True
        except Exception as exc:  # invalid signature, unknown key, or eBay unreachable
            logging.getLogger(__name__).warning("eBay notification signature not verified: %s", exc)
            return False
