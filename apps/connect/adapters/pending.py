"""Platforms whose integration is planned but not yet built.

They appear in the Connect screen with an explanation instead of a button.
"""
from .base import BaseAdapter


class ShopifyAdapter(BaseAdapter):
    platform = "shopify"
    label = "Shopify"
    unavailable_reason = (
        "Planned. Shopify requires a Partner account and app; new public apps must use the GraphQL Admin API "
        "(the REST Admin API is legacy). Build OAuth + HMAC verification and GraphQL order queries here."
    )


class AliExpressAdapter(BaseAdapter):
    platform = "aliexpress"
    label = "AliExpress"
    unavailable_reason = (
        "Needs approval on the AliExpress Open Platform, and dropshipping APIs need separate programme "
        "eligibility. Until approved, record AliExpress suppliers and offers manually in the supplier module."
    )


class AlibabaAdapter(BaseAdapter):
    platform = "alibaba"
    label = "Alibaba.com"
    unavailable_reason = (
        "Needs app approval and API permissions on the Alibaba.com Open Platform. Sourcing, quotations and "
        "negotiation are handled in the supplier module until then."
    )
