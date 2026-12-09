"""Demo marketplace: lets you exercise the whole sync pipeline with no external
accounts. Every record it creates is flagged ``is_demo`` and payment source
``demo`` — never treat these as real sales."""
import hashlib
import random
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from apps.orders.models import OrderStatus

from .base import BaseAdapter, NormalizedLine, NormalizedListing, NormalizedOrder

DEMO_ITEMS = [
    ("DEMO-ORG-01", "Adjustable Drawer Organiser", Decimal("15.00")),
    ("DEMO-ORG-02", "Stackable Pantry Bins (Set of 4)", Decimal("24.00")),
    ("DEMO-ORG-03", "Bamboo Desk Tidy", Decimal("18.50")),
    ("DEMO-ORG-04", "Packing Cubes Travel Set", Decimal("21.00")),
]
STATUSES = [OrderStatus.PAID, OrderStatus.PAID, OrderStatus.PROCESSING, OrderStatus.SHIPPED, OrderStatus.DELIVERED]


class DemoAdapter(BaseAdapter):
    platform = "demo"
    label = "Demo marketplace"
    auth_type = "instant"
    supports_orders = supports_listings = supports_tracking_push = True

    def _rng(self):
        seed = int(hashlib.sha256(f"{self.connection.pk}".encode()).hexdigest(), 16) % (2**32)
        return random.Random(seed)

    def fetch_orders(self, since):
        rng = self._rng()
        now = timezone.now()
        for n in range(1, 9):
            lines = []
            for i in range(rng.randint(1, 2)):
                sku, title, price = rng.choice(DEMO_ITEMS)
                lines.append(NormalizedLine(external_line_id=f"L{n}-{i}", title=title, sku=sku,
                                            quantity=rng.randint(1, 3), unit_price=price))
            shipping = Decimal("4.99")
            total = sum(l.unit_price * l.quantity for l in lines) + shipping
            yield NormalizedOrder(
                external_order_id=f"DEMO-{self.connection.pk}-{n:04d}",
                status=rng.choice(STATUSES), currency="USD", total=total, shipping_charged=shipping,
                placed_at=now - timedelta(days=n), lines=lines, paid=True, payment_reference=f"demo-pay-{n}",
                customer_name=f"Demo Customer {n}", customer_email=f"demo{n}@example.com",
                customer_external_id=f"demo-cust-{n}", shipping_address={"country": rng.choice(["US", "GB", "CA", "AU"])},
                raw_status="demo",
            )

    def fetch_listings(self):
        for sku, title, price in DEMO_ITEMS:
            yield NormalizedListing(external_id=f"demo-item-{sku}", sku=sku, title=title, price=price,
                                    currency="USD", quantity=25, status="active")

    def push_tracking(self, order, shipment):
        return "Demo marketplace accepted the tracking number (nothing was sent anywhere)."
