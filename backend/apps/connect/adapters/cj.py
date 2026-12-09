"""CJdropshipping — API v2.0.

Connect: in CJ go to My CJ → Authorization → API, create an API key, paste it
into Bizzangu (Connections → CJdropshipping). Bizzangu exchanges it for an access
token (valid 180 days) and refreshes it automatically.

Automatic orders are created with payType=2 ("pay with balance directly while
creating the order"), so keep enough balance in your CJ wallet.
Docs: https://developers.cjdropshipping.com/
Endpoints marked VERIFY should be checked against CJ's sandbox before going live.
"""
from datetime import datetime, timedelta, timezone as dt_tz
from decimal import Decimal

import requests

from .base import AdapterError, AuthorisationExpired, BaseAdapter, TokenSet
from .suppliers import (SupplierLine, SupplierOrderingMixin, SupplierOrderResult, SupplierOrderStatus, SupplierProduct,
                        SupplierQuote, SupplierVariant, ShipTo)

API = "https://developers.cjdropshipping.com/api2.0/v1"


def _dec(v):
    return Decimal(str(v or 0)).quantize(Decimal("0.01"))


class CJAdapter(SupplierOrderingMixin, BaseAdapter):
    platform = "cjdropshipping"
    label = "CJdropshipping"
    auth_type = "api_key"

    # ---------------- auth
    @classmethod
    def is_configured(cls):
        return True  # each client brings their own API key

    def connect_api_key(self, api_key):
        resp = requests.post(f"{API}/authentication/getAccessToken", json={"apiKey": api_key.strip()}, timeout=30)
        body = self._json(resp)
        data = body.get("data") or {}
        if not data.get("accessToken"):
            raise AdapterError(body.get("message") or "CJ rejected the API key.")
        return TokenSet(access_token=data["accessToken"], refresh_token=data.get("refreshToken", ""),
                        expires_in=self._seconds_until(data.get("accessTokenExpiryDate"), 179),
                        refresh_expires_in=self._seconds_until(data.get("refreshTokenExpiryDate"), 179),
                        external_account_id=str(data.get("openId") or ""), display_name="CJdropshipping account")

    def refresh(self):
        resp = requests.post(f"{API}/authentication/refreshAccessToken", json={"refreshToken": self.connection.refresh_token}, timeout=30)
        body = self._json(resp)
        data = body.get("data") or {}
        if not data.get("accessToken"):
            raise AuthorisationExpired("CJ token refresh failed; paste a new API key in Connections.")
        return TokenSet(access_token=data["accessToken"], refresh_token=data.get("refreshToken", ""),
                        expires_in=self._seconds_until(data.get("accessTokenExpiryDate"), 179))

    def auth_headers(self):
        return {"CJ-Access-Token": self.connection.access_token, "Content-Type": "application/json"}

    @staticmethod
    def _seconds_until(value, fallback_days):
        try:
            when = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if when.tzinfo is None:
                when = when.replace(tzinfo=dt_tz.utc)
            return max(int((when - datetime.now(dt_tz.utc)).total_seconds()), 60)
        except (TypeError, ValueError):
            return int(timedelta(days=fallback_days).total_seconds())

    @staticmethod
    def _json(resp):
        try:
            body = resp.json()
        except ValueError:
            raise AdapterError(f"CJ returned an unreadable response ({resp.status_code}).")
        if body.get("code") == 1600001:
            raise AuthorisationExpired("CJ access token is invalid or expired.")
        return body

    def call(self, method, path, **kw):
        body = self._json(self.request(method, f"{API}{path}", **kw))
        if body.get("result") is False or (body.get("code") not in (None, 200)):
            raise AdapterError(f"CJ: {body.get('message') or 'request failed'} (code {body.get('code')})")
        return body.get("data")

    # ---------------- quote
    def quote(self, lines, ship_to):
        start = self.connection.ship_from_country or "CN"
        options = self.call("POST", "/logistic/freightCalculate", json={
            "startCountryCode": start, "endCountryCode": ship_to.country, "zip": ship_to.postcode,
            "products": [{"quantity": l.quantity, "vid": l.ref} for l in lines]}) or []
        if not options:
            raise AdapterError(f"CJ has no shipping method from {start} to {ship_to.country} for these items.")
        preferred = (self.connection.preferred_logistic or "").lower()
        choice = next((o for o in options if preferred and o.get("logisticName", "").lower() == preferred), None) \
            or min(options, key=lambda o: float(o.get("logisticPrice") or 1e9))
        product_cost = Decimal("0")
        for l in lines:
            v = self.call("GET", "/product/variant/queryByVid", params={"vid": l.ref}) or {}  # VERIFY
            price = v.get("variantSellPrice")
            if price is None:
                raise AdapterError(f"CJ variant {l.ref} was not found or has no price.")
            product_cost += _dec(price) * l.quantity
        return SupplierQuote(product_cost=product_cost, shipping_cost=_dec(choice.get("logisticPrice")), currency="USD",
                             logistic_name=choice.get("logisticName", ""), from_country=start,
                             delivery_days=str(choice.get("logisticAging") or ""), raw={"options": options[:5]})

    # ---------------- order
    def place_order(self, reference, lines, ship_to, quote):
        payload = {
            "orderNumber": reference,          # our purchase-order reference: CJ uses it to reject duplicates
            "shippingCountryCode": ship_to.country, "shippingProvince": ship_to.region or ship_to.city,
            "shippingCity": ship_to.city, "shippingZip": ship_to.postcode, "shippingPhone": ship_to.phone or "0000000000",
            "shippingCustomerName": ship_to.name, "shippingAddress": ship_to.line1, "shippingAddress2": ship_to.line2,
            "email": ship_to.email, "remark": f"Bizzangu {reference}",
            "logisticName": quote.logistic_name, "fromCountryCode": quote.from_country or "CN",
            "payType": 2,                      # pay from CJ balance immediately
            "products": [{"vid": l.ref, "quantity": l.quantity} for l in lines],
        }
        if self.connection.is_sandbox:
            payload["isSandbox"] = 1           # VERIFY against CJ sandbox guide
        data = self.call("POST", "/shopping/order/createOrderV2", json=payload) or {}
        if not data.get("orderId"):
            raise AdapterError("CJ did not return an order id.")
        reasons = data.get("interceptOrderReasons")
        total = _dec(data.get("actualPayment") or data.get("orderAmount") or quote.total)
        status = str(data.get("orderStatus") or "")
        paid = status.upper() not in ("CREATED", "IN_CART", "UNPAID") and not reasons
        return SupplierOrderResult(supplier_order_id=str(data["orderId"]), total_cost=total, currency="USD", paid=paid,
                                   status=status or "CREATED", raw={k: data.get(k) for k in ("orderStatus", "orderAmount", "actualPayment", "interceptOrderReasons")})

    def order_status(self, supplier_order_id, reference):
        data = self.call("GET", "/shopping/order/getOrderDetail", params={"orderId": supplier_order_id or reference}) or {}
        status = str(data.get("orderStatus") or "")
        track = data.get("trackNumber") or ""
        return SupplierOrderStatus(status=status, shipped=bool(track) or status in ("SHIPPED", "DELIVERED"),
                                   tracking_number=track, carrier=data.get("logisticName") or "",
                                   tracking_url=f"https://cjpacket.com/?trackingNumber={track}" if track else "",
                                   cancelled=status == "CANCELLED")

    # ---------------- catalogue
    def fetch_product(self, product_id):
        data = self.call("GET", "/product/query", params={"pid": product_id}) or {}  # VERIFY
        if not data:
            raise AdapterError("CJ product not found. Use the product ID (pid) from the CJ product page.")
        images = data.get("productImageSet") or ([data["productImage"]] if data.get("productImage") else [])
        variants = [SupplierVariant(ref=str(v.get("vid")), name=v.get("variantNameEn") or v.get("variantKey") or data.get("productNameEn", ""),
                                    cost=_dec(v.get("variantSellPrice")), sku=v.get("variantSku", ""), image=v.get("variantImage", ""))
                    for v in (data.get("variants") or []) if v.get("vid")]
        return SupplierProduct(product_id=str(product_id), name=data.get("productNameEn") or data.get("productName", ""),
                               description=str(data.get("description") or "")[:5000], images=[i for i in images if i][:8],
                               variants=variants)
