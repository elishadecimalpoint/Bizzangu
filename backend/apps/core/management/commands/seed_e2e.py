"""Demo data for local exploration and the automated browser tests.
Refuses to run when DJANGO_DEBUG is off.

    python manage.py seed_e2e
"""
from decimal import Decimal

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Role, User
from apps.clients.models import Client
from apps.connect.services import start_authorisation, sync_orders
from apps.finance.models import Invoice, InvoiceLine
from apps.products.models import Listing, Product
from apps.storefront.models import DiscountCode, ShippingZone, TaxRate


class Command(BaseCommand):
    help = "Create demo users, orders, discounts, shipping zones and an invoice (development only)."

    def handle(self, *args, **opts):
        if not settings.DEBUG:
            raise CommandError("seed_e2e is for development and testing only.")
        call_command("setup_bizzangu")
        call_command("seed_demo")
        admin, _ = User.objects.get_or_create(username="wesley", defaults={
            "email": "wesley@bizzangu.test", "role": Role.ADMIN, "first_name": "Wesley", "is_staff": True, "is_superuser": True})
        admin.set_password("Demo-pass-2026!")
        admin.save()
        client, _ = Client.objects.get_or_create(code="CL-0001", defaults={
            "business_name": "Maple Home Goods (demo)", "country": "CA", "status": "active", "monthly_fee": 750, "email": "owner@maple.test"})
        owner, _ = User.objects.get_or_create(username="maple", defaults={
            "email": "owner@maple.test", "role": Role.CLIENT_OWNER, "client": client, "first_name": "Mia"})
        owner.set_password("Client-pass-2026!")
        owner.save()
        store = Client.objects.get(code=settings.STORE_CLIENT_CODE)
        if not Listing.objects.filter(channel="demo").exists():
            _, conn = start_authorisation(user=admin, client=store, platform="demo")
            for ext, sku in {"DEMO-ORG-01": "BIZ-0001", "DEMO-ORG-02": "BIZ-0002", "DEMO-ORG-03": "BIZ-0005", "DEMO-ORG-04": "BIZ-0008"}.items():
                p = Product.objects.get(client=store, sku=sku)
                Listing.objects.create(client=store, product=p, channel="demo", connection=conn, external_id=ext,
                                       price=p.selling_price, quantity=25, status="active")
            sync_orders(conn, admin)
        Listing.objects.filter(product__sku="BIZ-0007", channel="bizzangu_store").update(track_stock=True, quantity=3)
        DiscountCode.objects.get_or_create(client=store, code="WELCOME10", defaults={"kind": "percent", "value": 10, "description": "New customers"})
        for name, countries, rate, free, est, order in [
            ("United Kingdom", ["GB"], "3.99", "40", "5–8 business days", 1),
            ("North America", ["US", "CA"], "4.99", "50", "6–10 business days", 2),
            ("Rest of world", ["*"], "8.99", None, "8–15 business days", 9)]:
            ShippingZone.objects.get_or_create(client=store, name=name, defaults={
                "countries": countries, "rate": Decimal(rate), "free_over": Decimal(free) if free else None,
                "delivery_estimate": est, "sort_order": order})
        TaxRate.objects.get_or_create(client=store, country="GB", defaults={"name": "VAT", "rate": Decimal("20"),
                                                                           "registration_number": "GB000000000 (example)"})
        inv, created = Invoice.objects.get_or_create(number="INV-2026-0001", defaults={
            "client": client, "issue_date": "2026-12-01", "due_date": "2026-12-15", "status": "sent"})
        if created:
            InvoiceLine.objects.create(invoice=inv, description="Growth store management — December", unit_price=Decimal("750"))
        self.stdout.write(self.style.SUCCESS(
            "Demo ready. Staff: wesley / Demo-pass-2026!  Client: maple / Client-pass-2026!  Code: WELCOME10"))
