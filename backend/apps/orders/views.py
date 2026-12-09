from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core import audit
from apps.core.permissions import ORDER_WRITERS
from apps.core.viewsets import TenantPrimaryKeyRelatedField, TenantScopedViewSet
from apps.products.models import Listing, Product, SupplierOffer
from apps.suppliers.models import Supplier

from .models import Customer, Order, OrderItem, OrderStatus, OrderStatusHistory, Shipment
from .services import TransitionError, record_initial_status, transition


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "client", "name", "email", "phone", "country", "address", "channel",
                  "external_customer_id", "is_demo", "created_at"]
        extra_kwargs = {"client": {"required": False}}


class OrderItemSerializer(serializers.ModelSerializer):
    product = TenantPrimaryKeyRelatedField(queryset=Product.objects.all(), required=False, allow_null=True)
    listing = TenantPrimaryKeyRelatedField(queryset=Listing.objects.all(), required=False, allow_null=True)
    supplier_offer = TenantPrimaryKeyRelatedField(queryset=SupplierOffer.objects.all(), required=False, allow_null=True)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    line_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "listing", "supplier_offer", "title", "external_line_id", "external_sku",
                  "quantity", "unit_price", "unit_cost", "unit_shipping_cost", "supplier_order_ref",
                  "line_total", "line_cost"]


class StatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.username", default=None, read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = ["from_status", "to_status", "changed_by", "changed_by_name", "source", "note", "created_at"]


class ShipmentSerializer(serializers.ModelSerializer):
    order = TenantPrimaryKeyRelatedField(queryset=Order.objects.all())
    supplier = TenantPrimaryKeyRelatedField(queryset=Supplier.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Shipment
        fields = ["id", "order", "supplier", "carrier", "tracking_number", "tracking_url", "status",
                  "shipped_at", "delivered_at", "pushed_to_channel_at", "channel_push_error", "created_at"]
        read_only_fields = ["pushed_to_channel_at", "channel_push_error"]


class OrderSerializer(serializers.ModelSerializer):
    customer = TenantPrimaryKeyRelatedField(queryset=Customer.objects.all(), required=False, allow_null=True)
    items = OrderItemSerializer(many=True)
    status_history = StatusHistorySerializer(many=True, read_only=True)
    shipments = ShipmentSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="customer.name", default=None, read_only=True)
    total_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    gross_contribution = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    allowed_next_statuses = serializers.ListField(read_only=True)

    class Meta:
        model = Order
        fields = ["id", "client", "reference", "channel", "connection", "external_order_id", "customer",
                  "customer_name", "status", "allowed_next_statuses", "currency", "subtotal",
                  "shipping_charged", "tax", "discount_amount", "discount_code", "channel_fees", "total", "refunded_amount", "total_cost",
                  "gross_contribution", "payment_reference", "payment_source", "payment_verified_by",
                  "paid_at", "shipping_address", "placed_at", "notes", "is_demo", "items",
                  "status_history", "shipments", "created_at", "updated_at"]
        # Status and payment fields change only through the /transition/ action.
        read_only_fields = ["reference", "status", "subtotal", "total", "refunded_amount", "discount_amount", "discount_code", "payment_reference",
                            "payment_source", "payment_verified_by", "paid_at", "connection"]
        extra_kwargs = {"client": {"required": False}}

    def validate(self, attrs):
        client = attrs.get("client") or getattr(self.instance, "client", None)
        request = self.context["request"]
        if client is None and request.user.client_id:
            client = request.user.client
        if client is not None:
            if attrs.get("customer") and attrs["customer"].client_id != client.pk:
                raise serializers.ValidationError({"customer": "Customer belongs to a different client."})
            for item in attrs.get("items", []):
                for f in ("product", "listing", "supplier_offer"):
                    if item.get(f) is not None and item[f].client_id != client.pk:
                        raise serializers.ValidationError({"items": f"{f} belongs to a different client."})
        if self.instance is None and not attrs.get("items"):
            raise serializers.ValidationError({"items": "An order needs at least one item."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop("items")
        order = Order.objects.create(**validated_data)
        for item in items:
            offer = item.get("supplier_offer")
            if offer and "unit_cost" not in item:
                item["unit_cost"] = offer.purchase_cost
                item.setdefault("unit_shipping_cost", offer.shipping_cost)
            OrderItem.objects.create(order=order, **item)
        order.recalculate_totals()
        record_initial_status(order, user=self.context["request"].user)
        return order

    def update(self, instance, validated_data):
        if "items" in validated_data:
            raise serializers.ValidationError({"items": "Edit items through the admin or re-create the order."})
        return super().update(instance, validated_data)


class TransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=OrderStatus.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")
    payment_reference = serializers.CharField(required=False, allow_blank=True, default="")
    payment_source = serializers.ChoiceField(choices=Order.PaymentSource.choices, required=False, default="")


class CustomerViewSet(TenantScopedViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    write_roles = ORDER_WRITERS
    filterset_fields = ["channel", "country", "is_demo"]
    search_fields = ["name", "email", "phone"]


class OrderViewSet(TenantScopedViewSet):
    queryset = Order.objects.select_related("customer").prefetch_related(
        "items", "status_history__changed_by", "shipments")
    serializer_class = OrderSerializer
    write_roles = ORDER_WRITERS
    filterset_fields = ["status", "channel", "connection", "customer", "is_demo"]
    search_fields = ["reference", "external_order_id", "customer__name", "customer__email"]
    ordering_fields = ["placed_at", "total", "status"]
    http_method_names = ["get", "post", "patch", "head", "options"]  # orders are never deleted

    @action(detail=True, methods=["post"], url_path=r"items/(?P<item_id>\d+)")
    def update_item(self, request, pk=None, item_id=None):
        """Record the supplier's order number and actual cost for one line."""
        order = self.get_object()
        item = order.items.filter(pk=item_id).first()
        if item is None:
            return Response({"detail": "Item not found."}, status=status.HTTP_404_NOT_FOUND)
        changes = {}
        if "supplier_order_ref" in request.data:
            item.supplier_order_ref = str(request.data["supplier_order_ref"])[:120]
            changes["supplier_order_ref"] = item.supplier_order_ref
        for f in ("unit_cost", "unit_shipping_cost"):
            if f in request.data and request.data[f] not in ("", None):
                try:
                    from decimal import Decimal

                    setattr(item, f, Decimal(str(request.data[f])))
                    changes[f] = str(getattr(item, f))
                except Exception:
                    return Response({f: "Enter a number."}, status=status.HTTP_400_BAD_REQUEST)
        item.save()
        audit.record("orderitem.update", order, changes=changes, summary=f"{order.reference}: {item.title}")
        return Response(self.get_serializer(self.get_queryset().get(pk=order.pk)).data)

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        order = self.get_object()
        s = TransitionSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            order = transition(order, s.validated_data["status"], user=request.user, note=s.validated_data["note"],
                               payment_reference=s.validated_data["payment_reference"],
                               payment_source=s.validated_data["payment_source"])
        except TransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order = self.get_queryset().get(pk=order.pk)
        return Response(self.get_serializer(order).data)


class ShipmentViewSet(TenantScopedViewSet):
    queryset = Shipment.objects.select_related("order", "supplier")
    serializer_class = ShipmentSerializer
    write_roles = ORDER_WRITERS
    filterset_fields = ["status", "order", "supplier"]
    search_fields = ["tracking_number", "order__reference"]

    def resolve_client(self, data, instance):
        order = data.get("order") or (instance.order if instance else None)
        return order.client if order else None

    def perform_create(self, serializer):
        self._check_tenant(serializer)
        order = serializer.validated_data["order"]
        obj = serializer.save(client=order.client)
        audit.record("shipment.create", obj)
        if obj.tracking_number:
            from apps.core import notifications

            notifications.shipment_update(obj)

    @action(detail=True, methods=["post"], url_path="push-tracking")
    def push_tracking(self, request, pk=None):
        """Send tracking back to the sales channel the order came from."""
        shipment = self.get_object()
        conn = shipment.order.connection
        if conn is None:
            return Response({"detail": "This order did not come from a connected channel."},
                            status=status.HTTP_400_BAD_REQUEST)
        from apps.connect.services import push_tracking

        ok, message = push_tracking(shipment)
        code = status.HTTP_200_OK if ok else status.HTTP_502_BAD_GATEWAY
        return Response({"ok": ok, "detail": message, "pushed_at": shipment.pushed_to_channel_at or timezone.now()},
                        status=code)
