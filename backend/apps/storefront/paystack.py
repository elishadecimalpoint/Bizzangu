"""Minimal Paystack client: initialize, verify, webhook signature.

Docs: https://paystack.com/docs/api/transaction/
Customers pay on Paystack's hosted page; card details never touch Bizzangu.
"""
import hashlib
import hmac

import requests
from django.conf import settings


class PaystackError(Exception):
    pass


def _headers():
    if not settings.PAYSTACK_SECRET_KEY:
        raise PaystackError("Paystack is not configured (PAYSTACK_SECRET_KEY is empty).")
    return {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}", "Content-Type": "application/json"}


def initialize(*, email, amount_minor, currency, reference, callback_url, metadata):
    try:
        resp = requests.post(f"{settings.PAYSTACK_API_BASE}/transaction/initialize", headers=_headers(), timeout=30,
                             json={"email": email, "amount": amount_minor, "currency": currency,
                                   "reference": reference, "callback_url": callback_url, "metadata": metadata})
    except requests.RequestException as exc:
        raise PaystackError(f"Could not reach Paystack: {exc}") from exc
    body = resp.json() if resp.content else {}
    if resp.status_code != 200 or not body.get("status"):
        raise PaystackError(body.get("message") or f"Paystack returned {resp.status_code}")
    return body["data"]  # authorization_url, access_code, reference


def verify(reference):
    try:
        resp = requests.get(f"{settings.PAYSTACK_API_BASE}/transaction/verify/{reference}", headers=_headers(),
                            timeout=30)
    except requests.RequestException as exc:
        raise PaystackError(f"Could not reach Paystack: {exc}") from exc
    body = resp.json() if resp.content else {}
    if resp.status_code != 200 or not body.get("status"):
        raise PaystackError(body.get("message") or f"Paystack returned {resp.status_code}")
    return body["data"]  # status, amount, currency, id, channel, reference…


def valid_signature(raw_body: bytes, signature: str) -> bool:
    if not settings.PAYSTACK_SECRET_KEY or not signature:
        return False
    expected = hmac.new(settings.PAYSTACK_SECRET_KEY.encode(), raw_body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(expected, signature)
