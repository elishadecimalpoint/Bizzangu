"""Production bootstrap (no demo data). Safe to run on every deploy.

    python manage.py setup_bizzangu
"""
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.clients.models import Client, ServicePackage

PACKAGES = [
    ("Starter Store Management", "300.00", "One store, product uploads, order processing, monthly report."),
    ("Growth Store Management", "750.00", "Up to three channels, supplier coordination, customer support, weekly reports."),
    ("Enterprise Operations", "1800.00", "Multi-channel operations, dedicated team, analytics and automation."),
]


class Command(BaseCommand):
    help = "Create the internal store client and default service packages if they do not exist."

    def handle(self, *args, **opts):
        client, created = Client.objects.get_or_create(
            code=settings.STORE_CLIENT_CODE,
            defaults={"business_name": "Bizzangu Store (own retail)", "is_internal": True, "country": "KE",
                      "status": Client.Status.ACTIVE, "currency": settings.STORE_CURRENCY})
        self.stdout.write(f"{'Created' if created else 'Found'} internal store client {client.code}.")
        for name, fee, desc in PACKAGES:
            ServicePackage.objects.get_or_create(name=name, defaults={"monthly_fee": Decimal(fee), "description": desc})
        self.stdout.write(self.style.SUCCESS("Bizzangu is set up."))
