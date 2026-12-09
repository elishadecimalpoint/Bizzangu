"""Supplier ordering contract. A supplier adapter can quote, place and pay an
order, report its status and tracking, and import products into the catalogue."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class SupplierLine:
    ref: str            # supplier variant id / SKU (SupplierOffer.supplier_product_ref)
    quantity: int
    title: str = ""


@dataclass
class ShipTo:
    name: str
    line1: str
    city: str
    country: str        # ISO-2
    line2: str = ""
    region: str = ""
    postcode: str = ""
    phone: str = ""
    email: str = ""


@dataclass
class SupplierQuote:
    product_cost: Decimal
    shipping_cost: Decimal
    currency: str
    logistic_name: str
    from_country: str = ""
    delivery_days: str = ""
    raw: dict = field(default_factory=dict)

    @property
    def total(self) -> Decimal:
        return self.product_cost + self.shipping_cost


@dataclass
class SupplierOrderResult:
    supplier_order_id: str
    total_cost: Decimal
    currency: str
    paid: bool
    status: str = ""
    raw: dict = field(default_factory=dict)


@dataclass
class SupplierOrderStatus:
    status: str                 # supplier's own wording
    shipped: bool = False
    tracking_number: str = ""
    carrier: str = ""
    tracking_url: str = ""
    cancelled: bool = False


@dataclass
class SupplierVariant:
    ref: str
    name: str
    cost: Decimal
    sku: str = ""
    image: str = ""


@dataclass
class SupplierProduct:
    product_id: str
    name: str
    description: str
    images: list[str]
    variants: list[SupplierVariant]
    currency: str = "USD"


class SupplierOrderingMixin:
    """Mixed into BaseAdapter subclasses for suppliers with an ordering API."""

    is_supplier = True
    auth_type = "api_key"
    supports_auto_order = True

    def connect_api_key(self, api_key: str):  # returns TokenSet
        raise NotImplementedError

    def quote(self, lines: list[SupplierLine], ship_to: ShipTo) -> SupplierQuote:
        raise NotImplementedError

    def place_order(self, reference: str, lines: list[SupplierLine], ship_to: ShipTo, quote: SupplierQuote) -> SupplierOrderResult:
        raise NotImplementedError

    def order_status(self, supplier_order_id: str, reference: str) -> SupplierOrderStatus:
        raise NotImplementedError

    def fetch_product(self, product_id: str) -> SupplierProduct:
        raise NotImplementedError
