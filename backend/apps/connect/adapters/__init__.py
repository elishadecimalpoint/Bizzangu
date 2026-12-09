from .amazon import AmazonAdapter
from .bigbuy import BigBuyAdapter
from .cj import CJAdapter
from .base import AdapterError, AuthorisationExpired, BaseAdapter, NotSupported
from .demo import DemoAdapter
from .ebay import EbayAdapter
from .pending import AlibabaAdapter, AliExpressAdapter
from .shopify import ShopifyAdapter
from .woocommerce import WooCommerceAdapter

REGISTRY = {a.platform: a for a in [
    WooCommerceAdapter, ShopifyAdapter, EbayAdapter, AmazonAdapter, CJAdapter, BigBuyAdapter, AliExpressAdapter,
    AlibabaAdapter, DemoAdapter,
]}


def get_adapter_class(platform: str) -> type[BaseAdapter]:
    try:
        return REGISTRY[platform]
    except KeyError:
        raise NotSupported(f"Unknown platform '{platform}'.")


def get_adapter(connection) -> BaseAdapter:
    return get_adapter_class(connection.platform)(connection)


__all__ = ["REGISTRY", "get_adapter", "get_adapter_class", "AdapterError", "AuthorisationExpired", "NotSupported"]
