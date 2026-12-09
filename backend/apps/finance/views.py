from datetime import date

from django.conf import settings
from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, F, Sum
from django.db.models.functions import Coalesce
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.core.tenancy import accessible_client_ids
from apps.core.viewsets import TenantScopedViewSet
from apps.orders.models import PAID_STATUSES, Order, OrderItem

from .models import Expense, Invoice, InvoiceLine

FINANCE_WRITERS = {Role.STORE_MANAGER}
DEC = DecimalField(max_digits=14, decimal_places=2)


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ["id", "client", "date", "category", "description", "amount", "currency", "vendor", "order",
                  "receipt_reference", "created_at"]
        extra_kwargs = {"client": {"required": False}}


class InvoiceLineSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = InvoiceLine
        fields = ["id", "description", "quantity", "unit_price", "amount"]


class InvoiceSerializer(serializers.ModelSerializer):
    lines = InvoiceLineSerializer(many=True)
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    client_name = serializers.CharField(source="client.business_name", read_only=True)
    public_url = serializers.SerializerMethodField()

    def get_public_url(self, o):
        return f"{settings.SITE_URL.rstrip('/')}/invoice/{o.public_token}"

    class Meta:
        model = Invoice
        fields = ["id", "client", "client_name", "number", "issue_date", "due_date", "period_start", "period_end",
                  "currency", "status", "notes", "paid_at", "payment_reference", "lines", "total", "public_url", "created_at"]
        read_only_fields = ["number"]

    @transaction.atomic
    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        year = validated_data["issue_date"].year
        seq = Invoice.objects.filter(number__startswith=f"INV-{year}-").count() + 1
        invoice = Invoice.objects.create(number=f"INV-{year}-{seq:04d}", **validated_data)
        for l in lines:
            InvoiceLine.objects.create(invoice=invoice, **l)
        return invoice

    @transaction.atomic
    def update(self, instance, validated_data):
        lines = validated_data.pop("lines", None)
        instance = super().update(instance, validated_data)
        if lines is not None:
            if instance.status not in (Invoice.Status.DRAFT,):
                raise serializers.ValidationError({"lines": "Only draft invoices can have their lines changed."})
            instance.lines.all().delete()
            for l in lines:
                InvoiceLine.objects.create(invoice=instance, **l)
        return instance


class ExpenseViewSet(TenantScopedViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    write_roles = FINANCE_WRITERS
    read_roles = {Role.STORE_MANAGER, Role.DATA_ANALYST, Role.CLIENT_OWNER}
    filterset_fields = ["category", "currency", "order"]
    search_fields = ["description", "vendor"]


class InvoiceViewSet(TenantScopedViewSet):
    queryset = Invoice.objects.select_related("client").prefetch_related("lines")
    serializer_class = InvoiceSerializer
    write_roles = FINANCE_WRITERS
    read_roles = {Role.STORE_MANAGER, Role.DATA_ANALYST, Role.CLIENT_OWNER}
    filterset_fields = ["status", "currency"]
    search_fields = ["number", "client__business_name"]

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        return _pdf_response(self.get_object())


class FinanceSummaryView(APIView):
    """Profit & loss by currency for a date range: store/marketplace sales vs costs and expenses,
    plus agency invoicing. Currencies are never added together."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        if not (u.is_platform_admin or u.role in (Role.STORE_MANAGER, Role.DATA_ANALYST, Role.CLIENT_OWNER)):
            return Response({"detail": "Not permitted."}, status=403)
        ids = accessible_client_ids(u)
        if c := request.query_params.get("client"):
            ids = ids & {int(c)} if c.isdigit() else set()
        start = date.fromisoformat(request.query_params.get("start", date.today().replace(day=1).isoformat()))
        end = date.fromisoformat(request.query_params.get("end", date.today().isoformat()))
        orders = Order.objects.filter(client_id__in=ids, is_demo=False, status__in=PAID_STATUSES,
                                      placed_at__date__gte=start, placed_at__date__lte=end)
        rows = {}
        for r in orders.values("currency").annotate(
                revenue=Coalesce(Sum(F("total") - F("tax"), output_field=DEC), Decimal("0"), output_field=DEC),
                fees=Coalesce(Sum("channel_fees"), Decimal("0"), output_field=DEC),
                refunds=Coalesce(Sum("refunded_amount"), Decimal("0"), output_field=DEC)):
            rows[r["currency"]] = {**r, "cost_of_goods": Decimal("0"), "expenses": Decimal("0"),
                                   "invoiced": Decimal("0"), "invoice_paid": Decimal("0")}
        for cur, cost in OrderItem.objects.filter(order__in=orders).values_list("order__currency").annotate(
                c=Sum((F("unit_cost") + F("unit_shipping_cost")) * F("quantity"), output_field=DEC)):
            rows.setdefault(cur, self._blank(cur))["cost_of_goods"] = cost or Decimal("0")
        for cur, amt in Expense.objects.filter(client_id__in=ids, date__gte=start, date__lte=end) \
                .values_list("currency").annotate(a=Sum("amount")):
            rows.setdefault(cur, self._blank(cur))["expenses"] = amt
        for inv in Invoice.objects.filter(client_id__in=ids, issue_date__gte=start, issue_date__lte=end) \
                .exclude(status=Invoice.Status.VOID).prefetch_related("lines"):
            row = rows.setdefault(inv.currency, self._blank(inv.currency))
            row["invoiced"] += inv.total
            if inv.status == Invoice.Status.PAID:
                row["invoice_paid"] += inv.total
        for row in rows.values():
            row["gross_profit"] = row["revenue"] - row["refunds"] - row["fees"] - row["cost_of_goods"]
            row["net_after_expenses"] = row["gross_profit"] + row["invoice_paid"] - row["expenses"]
        return Response({"start": start, "end": end, "excludes_demo": True,
                         "by_currency": sorted(rows.values(), key=lambda r: r["currency"])})

    @staticmethod
    def _blank(cur):
        z = Decimal("0")
        return {"currency": cur, "revenue": z, "fees": z, "refunds": z, "cost_of_goods": z, "expenses": z,
                "invoiced": z, "invoice_paid": z}


# ----------------------------------------------------------------- PDFs and online payment
import logging  # noqa: E402
import secrets  # noqa: E402

from django.http import HttpResponse  # noqa: E402
from django.utils import timezone  # noqa: E402
from rest_framework.decorators import action  # noqa: E402
from rest_framework.permissions import AllowAny  # noqa: E402

from apps.core import audit  # noqa: E402
from apps.storefront import paystack  # noqa: E402

from .documents import amount_minor, invoice_pdf  # noqa: E402
from .models import InvoicePayment  # noqa: E402

logger = logging.getLogger("bizzangu")


def _pdf_response(inv):
    resp = HttpResponse(invoice_pdf(inv), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{inv.number}.pdf"'
    return resp




def public_invoice_data(inv):
    return {"number": inv.number, "client": inv.client.business_name, "issue_date": inv.issue_date, "due_date": inv.due_date,
            "currency": inv.currency, "status": inv.status, "status_label": inv.get_status_display(), "total": str(inv.total),
            "lines": [{"description": l.description, "quantity": str(l.quantity), "unit_price": str(l.unit_price),
                       "amount": str(l.amount)} for l in inv.lines.all()],
            "can_pay": inv.status in ("sent", "overdue") and bool(settings.PAYSTACK_SECRET_KEY)}


def confirm_invoice_payment(reference):
    p = InvoicePayment.objects.select_related("invoice").filter(reference=reference).first()
    if p is None:
        return None
    if p.status == "success":
        return p
    data = paystack.verify(reference)
    p.gateway_response = {k: data.get(k) for k in ("status", "amount", "currency", "id", "channel")}
    if data.get("status") == "success":
        if int(data.get("amount", -1)) != p.amount_minor or data.get("currency") != p.currency:
            p.status = "mismatch"
        else:
            p.status, p.verified_at = "success", timezone.now()
            inv = p.invoice
            if inv.status != Invoice.Status.PAID:
                inv.status, inv.paid_at, inv.payment_reference = Invoice.Status.PAID, timezone.localdate(), f"paystack:{reference}"
                inv.save(update_fields=["status", "paid_at", "payment_reference", "updated_at"])
                audit.record("invoice.paid_online", inv, summary=f"{inv.number} paid via Paystack")
    elif data.get("status") in ("failed", "reversed", "abandoned"):
        p.status = "failed"
    p.save()
    return p


class PublicInvoiceView(APIView):
    """Secret-link invoice view for clients: see it, download the PDF, pay by card."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get_invoice(self, token):
        return Invoice.objects.select_related("client").prefetch_related("lines") \
            .exclude(status__in=[Invoice.Status.DRAFT, Invoice.Status.VOID]).filter(public_token=token).first()

    def get(self, request, token, mode=None):
        inv = self.get_invoice(token)
        if inv is None:
            return Response({"detail": "Invoice not found."}, status=404)
        if mode == "pdf":
            return _pdf_response(inv)
        if mode == "verify":
            try:
                confirm_invoice_payment(request.query_params.get("reference", ""))
            except paystack.PaystackError as exc:
                return Response({"detail": str(exc)}, status=502)
            inv.refresh_from_db()
        return Response(public_invoice_data(inv))

    def post(self, request, token, mode=None):
        inv = self.get_invoice(token)
        if inv is None or mode != "pay":
            return Response({"detail": "Invoice not found."}, status=404)
        if inv.status not in (Invoice.Status.SENT, Invoice.Status.OVERDUE):
            return Response({"detail": "This invoice can't be paid online."}, status=400)
        email = inv.client.email or str(request.data.get("email", ""))
        if not email:
            return Response({"detail": "Enter the email to send the receipt to."}, status=400)
        ref = f"{inv.number}-{secrets.token_hex(3).upper()}"
        try:
            data = paystack.initialize(email=email, amount_minor=amount_minor(inv.total), currency=inv.currency,
                                       reference=ref, metadata={"invoice": inv.number},
                                       callback_url=f"{settings.SITE_URL.rstrip('/')}/invoice/{inv.public_token}")
        except paystack.PaystackError as exc:
            return Response({"detail": str(exc)}, status=400)
        InvoicePayment.objects.create(invoice=inv, reference=ref, amount_minor=amount_minor(inv.total), currency=inv.currency)
        return Response({"redirect_url": data["authorization_url"], "reference": ref})
