"""CSV exports of the user's own data (tenant-scoped)."""
import csv

from django.http import StreamingHttpResponse
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.core import audit
from apps.core.tenancy import accessible_client_ids
from apps.finance.models import Expense, Invoice
from apps.orders.models import Customer, Order, OrderItem
from apps.products.models import Product
from apps.suppliers.models import Supplier

EXPORT_ROLES = {Role.ADMIN, Role.STORE_MANAGER, Role.DATA_ANALYST, Role.CLIENT_OWNER, Role.ORDER_OFFICER}


def _safe(v):
    """Prevent spreadsheet formula injection."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


class Echo:
    def write(self, value):
        return value


EXPORTS = {
    "orders": (lambda ids: Order.objects.filter(client_id__in=ids).select_related("client", "customer").order_by("-placed_at"),
               ["Reference", "Client", "Placed", "Channel", "External ID", "Customer", "Email", "Status", "Currency",
                "Subtotal", "Discount", "Shipping", "Tax", "Fees", "Refunded", "Total", "Payment ref", "Demo"],
               lambda o: [o.reference, o.client.code, o.placed_at.isoformat(), o.channel, o.external_order_id,
                          o.customer.name if o.customer else "", o.customer.email if o.customer else "", o.status, o.currency,
                          o.subtotal, o.discount_amount, o.shipping_charged, o.tax, o.channel_fees, o.refunded_amount, o.total,
                          o.payment_reference, "yes" if o.is_demo else ""]),
    "order-items": (lambda ids: OrderItem.objects.filter(order__client_id__in=ids).select_related("order").order_by("-order__placed_at"),
                    ["Order", "Placed", "Status", "Title", "SKU", "Qty", "Unit price", "Unit cost", "Unit shipping cost", "Supplier order ref"],
                    lambda i: [i.order.reference, i.order.placed_at.isoformat(), i.order.status, i.title, i.external_sku, i.quantity,
                               i.unit_price, i.unit_cost, i.unit_shipping_cost, i.supplier_order_ref]),
    "products": (lambda ids: Product.objects.filter(client_id__in=ids).select_related("category", "client").prefetch_related("supplier_offers"),
                 ["SKU", "Name", "Client", "Category", "Status", "Selling price", "Currency", "Landed cost", "Gross contribution", "Demo"],
                 lambda p: [p.sku, p.name, p.client.code, p.category.name if p.category else "", p.status, p.selling_price, p.currency,
                            p.landed_cost, p.gross_contribution, "yes" if p.is_demo else ""]),
    "customers": (lambda ids: Customer.objects.filter(client_id__in=ids).select_related("client"),
                  ["Name", "Email", "Phone", "Country", "Channel", "Client", "Created"],
                  lambda c: [c.name, c.email, c.phone, c.country, c.channel, c.client.code, c.created_at.isoformat()]),
    "suppliers": (lambda ids: Supplier.objects.filter(client_id__in=ids).select_related("client"),
                  ["Name", "Source", "Country", "Contact", "Email", "Verification", "Active", "Client"],
                  lambda s: [s.name, s.source, s.country, s.contact_name, s.contact_email, s.verification_status, s.is_active, s.client.code]),
    "expenses": (lambda ids: Expense.objects.filter(client_id__in=ids).select_related("client"),
                 ["Date", "Category", "Description", "Amount", "Currency", "Vendor", "Receipt", "Client"],
                 lambda e: [e.date, e.category, e.description, e.amount, e.currency, e.vendor, e.receipt_reference, e.client.code]),
    "invoices": (lambda ids: Invoice.objects.filter(client_id__in=ids).select_related("client").prefetch_related("lines"),
                 ["Number", "Client", "Issued", "Due", "Status", "Currency", "Total", "Paid on", "Payment ref"],
                 lambda i: [i.number, i.client.business_name, i.issue_date, i.due_date, i.status, i.currency, i.total, i.paid_at, i.payment_reference]),
}


class ExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, kind):
        if request.user.role not in EXPORT_ROLES and not request.user.is_superuser:
            return Response({"detail": "Your role can't export data."}, status=403)
        if kind not in EXPORTS:
            return Response({"detail": "Unknown export."}, status=404)
        ids = accessible_client_ids(request.user)
        if (c := request.query_params.get("client")) and c.isdigit():
            ids &= {int(c)}
        query, header, row = EXPORTS[kind]
        writer = csv.writer(Echo())

        def rows():
            yield "﻿" + writer.writerow(header)  # BOM so Excel opens UTF-8 correctly
            for obj in query(ids).iterator(chunk_size=500) if not kind in ("products", "invoices") else query(ids):
                yield writer.writerow([_safe(v) for v in row(obj)])

        audit.record("data.export", summary=f"Exported {kind}")
        resp = StreamingHttpResponse(rows(), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="bizzangu-{kind}-{timezone.localdate()}.csv"'
        return resp
