"""Creates clearly labelled demonstration data for the home-organisation niche.

    python manage.py seed_demo

All figures are illustrative. Every record is flagged is_demo=True.
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.clients.models import Client, ServicePackage
from apps.products.models import Category, Listing, Product, SupplierOffer
from apps.suppliers.models import Supplier

CATALOGUE = [
    # sku, name, category, purchase, shipping, price
    ("BIZ-0001", "Adjustable Drawer Organiser", "Home Storage", "5.00", "2.00", "15.00"),
    ("BIZ-0002", "Stackable Pantry Bins (Set of 4)", "Kitchen Organisers", "8.40", "3.10", "24.00"),
    ("BIZ-0003", "Expandable Spice Rack", "Kitchen Organisers", "6.20", "2.40", "17.50"),
    ("BIZ-0004", "Under-Sink Two-Tier Shelf", "Kitchen Organisers", "9.80", "3.60", "27.00"),
    ("BIZ-0005", "Bamboo Desk Tidy", "Desk Accessories", "6.50", "2.20", "18.50"),
    ("BIZ-0006", "Cable Management Box", "Desk Accessories", "4.70", "1.90", "14.00"),
    ("BIZ-0007", "Monitor Stand with Drawer", "Desk Accessories", "11.30", "4.20", "32.00"),
    ("BIZ-0008", "Packing Cubes Travel Set (6 pcs)", "Travel Organisers", "7.10", "2.30", "21.00"),
    ("BIZ-0009", "Toiletry Hanging Bag", "Travel Organisers", "4.90", "1.80", "15.50"),
    ("BIZ-0010", "Tech Pouch Organiser", "Travel Organisers", "3.80", "1.60", "12.50"),
    ("BIZ-0011", "Vacuum Storage Bags (Set of 8)", "Home Storage", "6.90", "2.90", "19.00"),
    ("BIZ-0012", "Foldable Fabric Storage Cubes", "Home Storage", "7.60", "3.40", "22.00"),
    ("BIZ-0013", "Over-Door Shoe Organiser", "General Household", "5.40", "2.50", "16.00"),
    ("BIZ-0014", "Clear Fridge Organiser Bins", "Kitchen Organisers", "6.00", "2.70", "18.00"),
    ("BIZ-0015", "Wall-Mounted Key & Mail Holder", "General Household", "4.20", "1.70", "13.50"),
    ("BIZ-0016", "Rotating Makeup Organiser", "General Household", "7.30", "2.60", "20.00"),
]


class Command(BaseCommand):
    help = "Seed Bizzangu's internal store with demonstration products and suppliers."

    @transaction.atomic
    def handle(self, *args, **opts):
        ServicePackage.objects.get_or_create(name="Store Management – Starter", defaults={"monthly_fee": Decimal("300")})
        ServicePackage.objects.get_or_create(name="Store Management – Growth", defaults={"monthly_fee": Decimal("750")})
        internal, _ = Client.objects.get_or_create(
            code="BZ-INTERNAL", defaults={"business_name": "Bizzangu Store (own retail)", "is_internal": True,
                                          "country": "KE", "status": Client.Status.ACTIVE})
        sup_a, _ = Supplier.objects.get_or_create(
            client=internal, name="Demonstration Supplier A",
            defaults={"source": Supplier.Source.ALIEXPRESS, "country": "CN", "typical_dispatch_days": 3,
                      "shipping_methods": "Standard tracked", "is_demo": True})
        sup_b, _ = Supplier.objects.get_or_create(
            client=internal, name="Demonstration Supplier B",
            defaults={"source": Supplier.Source.ALIBABA, "country": "CN", "typical_dispatch_days": 7,
                      "shipping_methods": "Sea freight, air freight", "is_demo": True})
        for sku, name, cat_name, cost, ship, price in CATALOGUE:
            cat, _ = Category.objects.get_or_create(client=internal, slug=slugify(cat_name), defaults={"name": cat_name})
            product, created = Product.objects.get_or_create(
                client=internal, sku=sku,
                defaults={"name": name, "category": cat, "selling_price": Decimal(price), "status": Product.Status.ACTIVE,
                          "delivery_estimate": "7–15 business days", "is_demo": True,
                          "description": f"{name}. Demonstration product — figures are illustrative."})
            if created:
                SupplierOffer.objects.create(client=internal, product=product, supplier=sup_a, is_primary=True,
                                             supplier_product_ref=f"DEMO-A-{sku}", purchase_cost=Decimal(cost),
                                             supplier_product_url=f"https://supplier-a.example/products/{sku.lower()}",
                                             shipping_cost=Decimal(ship), dispatch_days=3)
                SupplierOffer.objects.create(client=internal, product=product, supplier=sup_b,
                                             supplier_product_ref=f"DEMO-B-{sku}", minimum_order_qty=200,
                                             purchase_cost=(Decimal(cost) * Decimal("0.7")).quantize(Decimal("0.01")),
                                             shipping_cost=Decimal("0.90"), dispatch_days=12)
                Listing.objects.create(client=internal, product=product, channel="bizzangu_store",
                                       price=Decimal(price), quantity=50, status=Listing.Status.ACTIVE)
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(CATALOGUE)} demonstration products for {internal}. All are flagged is_demo."))
