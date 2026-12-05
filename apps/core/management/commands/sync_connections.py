"""Run from cron / a scheduler, e.g. every 15 minutes:
    python manage.py sync_connections
"""
from django.core.management.base import BaseCommand

from apps.connect.adapters import get_adapter_class
from apps.connect.models import MarketplaceConnection
from apps.connect.services import sync_orders


class Command(BaseCommand):
    help = "Import new and updated orders from every active, auto-sync connection."

    def add_arguments(self, parser):
        parser.add_argument("--platform", help="Only this platform")

    def handle(self, *args, **opts):
        qs = MarketplaceConnection.objects.filter(status=MarketplaceConnection.Status.ACTIVE, auto_sync=True)
        if opts.get("platform"):
            qs = qs.filter(platform=opts["platform"])
        for conn in qs.select_related("client"):
            if not get_adapter_class(conn.platform).supports_orders:
                continue
            run = sync_orders(conn)
            self.stdout.write(f"{conn}: {run.status} (+{run.created_count} new, {run.updated_count} updated, "
                              f"{run.error_count} errors) {run.message}")
