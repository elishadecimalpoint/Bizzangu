from django.db import models


class Platform(models.TextChoices):
    """External systems Bizzangu Connect can link to."""

    WOOCOMMERCE = "woocommerce", "WooCommerce"
    SHOPIFY = "shopify", "Shopify"
    EBAY = "ebay", "eBay"
    AMAZON = "amazon", "Amazon"
    ALIEXPRESS = "aliexpress", "AliExpress"
    ALIBABA = "alibaba", "Alibaba.com"
    CJ = "cjdropshipping", "CJdropshipping"
    BIGBUY = "bigbuy", "BigBuy"
    DEMO = "demo", "Demo marketplace (test data)"


SALES_PLATFORMS = {Platform.WOOCOMMERCE, Platform.SHOPIFY, Platform.EBAY, Platform.AMAZON, Platform.DEMO}
SOURCING_PLATFORMS = {Platform.ALIEXPRESS, Platform.ALIBABA, Platform.CJ, Platform.BIGBUY}
# Suppliers Bizzangu can buy from automatically through their APIs
ORDERING_PLATFORMS = {Platform.CJ, Platform.BIGBUY}


class SalesChannel(models.TextChoices):
    """Where an order or listing lives."""

    MANUAL = "manual", "Manual / phone / email"
    BIZZANGU_STORE = "bizzangu_store", "Bizzangu Store"
    WOOCOMMERCE = "woocommerce", "WooCommerce"
    SHOPIFY = "shopify", "Shopify"
    EBAY = "ebay", "eBay"
    AMAZON = "amazon", "Amazon"
    DEMO = "demo", "Demo marketplace"
