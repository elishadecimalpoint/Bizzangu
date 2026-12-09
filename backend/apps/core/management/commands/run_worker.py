"""Long-running background worker (one container in production).

Every SYNC_INTERVAL_MINUTES: imports orders from active connections,
re-checks unconfirmed Paystack payments, marks overdue invoices, and
clears expired OAuth states.
"""
import logging
import signal
import time
from datetime import timedelta

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from django.utils import timezone

logger = logging.getLogger("bizzangu")


class Command(BaseCommand):
    help = "Run scheduled background jobs forever."

    def handle(self, *args, **opts):
        self.running = True
        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)
        interval = max(settings.SYNC_INTERVAL_MINUTES, 1) * 60
        self.stdout.write(f"Worker started; running jobs every {interval // 60} min.")
        while self.running:
            started = time.monotonic()
            close_old_connections()
            for job in (self.sync_marketplaces, self.recheck_payments, self.purchasing, self.housekeeping):
                try:
                    job()
                except Exception:
                    logger.exception("Worker job %s failed", job.__name__)
            while self.running and time.monotonic() - started < interval:
                time.sleep(5)
        self.stdout.write("Worker stopped.")

    def stop(self, *args):
        self.running = False

    def sync_marketplaces(self):
        call_command("sync_connections")

    def purchasing(self):
        """Place pending supplier orders, retry failures, and pull tracking numbers."""
        from apps.procurement.services import run_due

        run_due()

    def recheck_payments(self):
        """Catch payments whose webhook was missed: re-verify recent initiated Paystack payments."""
        if not settings.PAYSTACK_SECRET_KEY:
            return
        from apps.storefront.models import Payment
        from apps.storefront.services import confirm_payment

        cutoff = timezone.now() - timedelta(hours=24)
        for p in Payment.objects.filter(provider="paystack", status="initiated", created_at__gte=cutoff,
                                        created_at__lte=timezone.now() - timedelta(minutes=5))[:100]:
            try:
                confirm_payment(p.reference)
            except Exception:
                logger.warning("Re-check failed for %s", p.reference)

    def housekeeping(self):
        from apps.connect.models import OAuthState
        from apps.finance.models import Invoice

        OAuthState.objects.filter(created_at__lt=timezone.now() - timedelta(days=1)).delete()
        Invoice.objects.filter(status=Invoice.Status.SENT, due_date__lt=timezone.localdate()) \
            .update(status=Invoice.Status.OVERDUE)
