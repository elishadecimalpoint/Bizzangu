"""Dashboard statistics — every number is computed from stored records.

Demonstration data is excluded unless ``?include_demo=1`` is passed, and the
response always says how many demo records exist so the UI can label them.
"""
from decimal import Decimal

from django.db.models import Count, DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.clients.models import Client
from apps.core.tenancy import accessible_client_ids
from apps.orders.models import PAID_STATUSES, Customer, Order, OrderItem, OrderStatus
from apps.products.models import Product
from apps.suppliers.models import Supplier

ZERO = Value(Decimal("0"), output_field=DecimalField(max_digits=14, decimal_places=2))


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        ids = accessible_client_ids(request.user)
        client_param = request.query_params.get("client")
        if client_param:
            ids = {int(client_param)} & ids if client_param.isdigit() else set()
        include_demo = request.query_params.get("include_demo") in ("1", "true", "yes")
        demo_q = Q() if include_demo else Q(is_demo=False)

        orders = Order.objects.filter(demo_q, client_id__in=ids)
        paid_orders = orders.filter(status__in=PAID_STATUSES)
        by_status = dict(orders.values_list("status").annotate(n=Count("id")).values_list("status", "n"))

        revenue_by_currency = list(
            paid_orders.values("currency").annotate(
                revenue=Coalesce(Sum(F("total") - F("tax"), output_field=DecimalField(max_digits=14, decimal_places=2)), ZERO),
                refunds=Coalesce(Sum("refunded_amount"), ZERO),
                fees=Coalesce(Sum("channel_fees"), ZERO),
            ).order_by("currency"))
        costs = dict(
            OrderItem.objects.filter(order__in=paid_orders).values("order__currency").annotate(
                c=Coalesce(Sum((F("unit_cost") + F("unit_shipping_cost")) * F("quantity"),
                               output_field=DecimalField(max_digits=14, decimal_places=2)), ZERO),
            ).values_list("order__currency", "c"))
        for row in revenue_by_currency:
            row["product_and_shipping_costs"] = costs.get(row["currency"], Decimal("0"))
            row["gross_contribution"] = row["revenue"] - row["refunds"] - row["fees"] - row["product_and_shipping_costs"]

        clients = Client.objects.filter(pk__in=ids)
        demo_counts = {
            "orders": Order.objects.filter(client_id__in=ids, is_demo=True).count(),
            "products": Product.objects.filter(client_id__in=ids, is_demo=True).count(),
            "suppliers": Supplier.objects.filter(client_id__in=ids, is_demo=True).count(),
        }
        return Response({
            "includes_demo_data": include_demo,
            "demo_records_available": demo_counts,
            "orders": {
                "total": orders.count(),
                "pending": by_status.get(OrderStatus.PENDING, 0) + by_status.get(OrderStatus.PAYMENT_PENDING, 0),
                "processing": sum(by_status.get(s, 0) for s in (OrderStatus.PAID, OrderStatus.PROCESSING,
                                                                OrderStatus.SUPPLIER_CONFIRMED)),
                "shipped": by_status.get(OrderStatus.SHIPPED, 0) + by_status.get(OrderStatus.IN_TRANSIT, 0),
                "delivered": by_status.get(OrderStatus.DELIVERED, 0),
                "cancelled": by_status.get(OrderStatus.CANCELLED, 0),
                "refund_pending": by_status.get(OrderStatus.REFUND_PENDING, 0),
                "refunded": by_status.get(OrderStatus.REFUNDED, 0),
                "by_status": by_status,
            },
            # Currencies are reported separately; they are never added together.
            "revenue_by_currency": revenue_by_currency,
            "customers": Customer.objects.filter(demo_q, client_id__in=ids).count(),
            "active_suppliers": Supplier.objects.filter(demo_q, client_id__in=ids, is_active=True).count(),
            "products": Product.objects.filter(demo_q, client_id__in=ids).count(),
            "client_contracts": {
                "active": clients.filter(status=Client.Status.ACTIVE, is_internal=False).count(),
                "total": clients.filter(is_internal=False).count(),
            } if request.user.is_bizzangu_staff else None,
        })
