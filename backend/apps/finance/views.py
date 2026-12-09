from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, F, Sum
from django.db.models.functions import Coalesce
from rest_framework import serializers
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

    class Meta:
        model = Invoice
        fields = ["id", "client", "client_name", "number", "issue_date", "due_date", "period_start", "period_end",
                  "currency", "status", "notes", "paid_at", "payment_reference", "lines", "total", "created_at"]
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
