"""BigBuy — REST API (European dropshipping wholesaler).

Connect: BigBuy control panel → My account → Synchronise with BigBuy → copy the
production (or sandbox) API key and paste it into Bizzangu. Automatic orders need
a payment method configured in BigBuy (e.g. the BigBuy wallet, "moneybox").
Prices are in EUR. Docs: https://api.bigbuy.eu/rest/doc
Endpoints marked VERIFY must be checked in BigBuy's sandbox before going live.
"""
from decimal import Decimal

import requests

from .base import AdapterError, BaseAdapter, TokenSet
from .suppliers import (SupplierOrderingMixin, SupplierOrderResult, SupplierOrderStatus, SupplierProduct, SupplierQuote,
                        SupplierVariant)


def _dec(v):
    return Decimal(str(v or 0)).quantize(Decimal("0.01"))


class BigBuyAdapter(SupplierOrderingMixin, BaseAdapter):
    platform = "bigbuy"
    label = "BigBuy"
    auth_type = "api_key"

    @classmethod
    def is_configured(cls):
        return True

    @property
    def base(self):
        return "https://api.sandbox.bigbuy.eu" if self.connection and self.connection.is_sandbox else "https://api.bigbuy.eu"

    def auth_headers(self):
        return {"Authorization": f"Bearer {self.connection.api_key}", "Content-Type": "application/json", "Accept": "application/json"}

    def connect_api_key(self, api_key):
        base = "https://api.sandbox.bigbuy.eu" if self.connection and self.connection.is_sandbox else "https://api.bigbuy.eu"
        resp = requests.get(f"{base}/rest/user/purse.json", headers={"Authorization": f"Bearer {api_key.strip()}"}, timeout=30)  # VERIFY
        if resp.status_code in (401, 403):
            raise AdapterError("BigBuy rejected the API key.")
        if resp.status_code >= 400:
            raise AdapterError(f"BigBuy returned {resp.status_code} while checking the key.")
        return TokenSet(display_name="BigBuy account")

    def ensure_token(self):
        return None  # API key auth, nothing to refresh

    def _products(self, lines):
        return [{"reference": l.ref, "quantity": l.quantity} for l in lines]

    def quote(self, lines, ship_to):
        data = self.request("POST", f"{self.base}/rest/shipping/orders.json", json={"order": {
            "delivery": {"isoCountry": ship_to.country, "postcode": ship_to.postcode}, "products": self._products(lines)}}).json()
        options = data.get("shippingOptions") or []
        if not options:
            raise AdapterError(f"BigBuy can't ship these items to {ship_to.country}.")
        preferred = (self.connection.preferred_logistic or "").lower()
        choice = next((o for o in options if preferred and (o.get("shippingService") or {}).get("name", "").lower() == preferred), None) \
            or min(options, key=lambda o: float(o.get("cost") or 1e9))
        product_cost = Decimal("0")
        for l in lines:
            p = self.request("GET", f"{self.base}/rest/catalog/productinformationbysku/{l.ref}.json").json()  # VERIFY
            info = p[0] if isinstance(p, list) and p else p
            price = (info or {}).get("wholesalePrice")
            if price is None:
                raise AdapterError(f"BigBuy SKU {l.ref} was not found or has no price.")
            product_cost += _dec(price) * l.quantity
        svc = choice.get("shippingService") or {}
        return SupplierQuote(product_cost=product_cost, shipping_cost=_dec(choice.get("cost")), currency="EUR",
                             logistic_name=svc.get("name", ""), delivery_days=str(svc.get("delay") or ""), raw={"options": options[:5]})

    def place_order(self, reference, lines, ship_to, quote):
        first, _, last = ship_to.name.partition(" ")
        payload = {"order": {
            "internalReference": reference, "language": "en",
            "paymentMethod": self.connection.payment_method or "moneybox",
            "carriers": [{"name": quote.logistic_name}],
            "shippingAddress": {"firstName": first, "lastName": last or first, "country": ship_to.country,
                                "postcode": ship_to.postcode, "town": ship_to.city, "address": f"{ship_to.line1} {ship_to.line2}".strip(),
                                "phone": ship_to.phone or "000000000", "email": ship_to.email, "comment": ""},
            "products": self._products(lines)}}
        resp = self.request("POST", f"{self.base}/rest/order/create.json", json=payload)  # VERIFY
        location = resp.headers.get("Location", "")
        order_id = location.rstrip("/").split("/")[-1] if location else str((resp.json() if resp.content else {}).get("id", ""))
        if not order_id:
            raise AdapterError("BigBuy did not return an order id.")
        return SupplierOrderResult(supplier_order_id=order_id, total_cost=quote.total, currency="EUR", paid=True, status="created")

    def order_status(self, supplier_order_id, reference):
        data = self.request("POST", f"{self.base}/rest/tracking/orders.json", json={"orders": [{"id": supplier_order_id}]}).json()  # VERIFY
        row = (data or [{}])[0] if isinstance(data, list) else data
        trackings = (row or {}).get("trackings") or []
        t = trackings[0] if trackings else {}
        number = t.get("trackingNumber", "")
        carrier = (t.get("carrier") or {}).get("name", "") if isinstance(t.get("carrier"), dict) else t.get("carrier", "")
        return SupplierOrderStatus(status="shipped" if number else "processing", shipped=bool(number),
                                   tracking_number=number, carrier=carrier or "", tracking_url=t.get("statusUrl", ""))

    def fetch_product(self, product_id):
        p = self.request("GET", f"{self.base}/rest/catalog/productinformationbysku/{product_id}.json").json()  # VERIFY
        info = p[0] if isinstance(p, list) and p else (p or {})
        if not info:
            raise AdapterError("BigBuy product not found. Use the product SKU.")
        return SupplierProduct(product_id=str(product_id), name=info.get("name", product_id), description=str(info.get("description", ""))[:5000],
                               images=[], currency="EUR",
                               variants=[SupplierVariant(ref=str(product_id), name=info.get("name", product_id), cost=_dec(info.get("wholesalePrice")), sku=str(product_id))])
