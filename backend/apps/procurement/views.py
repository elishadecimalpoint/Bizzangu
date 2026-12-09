from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import Role
from apps.core.permissions import RoleWritePermission
from apps.core.tenancy import accessible_client_ids

from . import services
from .models import PurchaseEvent, PurchaseOrder, PurchaseOrderLine

BUYERS = {Role.ORDER_OFFICER, Role.STORE_MANAGER, Role.SUPPLIER_COORDINATOR, Role.CLIENT_OWNER}


class LineSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source="order_item.title", read_only=True)

    class Meta:
        model = PurchaseOrderLine
        fields = ["id", "title", "supplier_ref", "supplier_url", "quantity", "expected_unit_cost"]


class EventSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.username", default=None, read_only=True)

    class Meta:
        model = PurchaseEvent
        fields = ["created_at", "kind", "message", "actor_name"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    lines = LineSerializer(many=True, read_only=True)
    events = EventSerializer(many=True, read_only=True)
    order_reference = serializers.CharField(source="order.reference", read_only=True)
    order_is_demo = serializers.BooleanField(source="order.is_demo", read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", default=None, read_only=True)
    supplier_store_url = serializers.CharField(source="supplier.store_url", default="", read_only=True)
    supplier_has_api = serializers.SerializerMethodField()
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    ship_to = serializers.SerializerMethodField()
    margin = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseOrder
        fields = ["id", "reference", "order", "order_reference", "order_is_demo", "supplier", "supplier_name", "supplier_store_url", "supplier_has_api", "status",
                  "status_label", "automatic", "review_reason", "expected_cost", "quoted_cost", "actual_cost", "cost_currency",
                  "revenue_allocated", "revenue_currency", "margin", "logistic_name", "supplier_order_id", "supplier_status",
                  "tracking_number", "carrier", "tracking_url", "attempts", "next_attempt_at", "last_error", "placed_at",
                  "shipped_at", "lines", "events", "ship_to", "created_at"]

    def get_ship_to(self, obj):
        a = obj.order.shipping_address or {}
        c = obj.order.customer
        return {"name": c.name if c else "", "email": c.email if c else "", "phone": c.phone if c else "", **a}

    def get_supplier_has_api(self, obj):
        return bool(obj.connection_id)

    def get_margin(self, obj):
        cost = obj.actual_cost if obj.actual_cost is not None else obj.quoted_cost if obj.quoted_cost is not None else obj.expected_cost
        conv = services.convert(cost, obj.cost_currency, obj.revenue_currency)
        return str(obj.revenue_allocated - conv) if conv is not None else None


class ManualSerializer(serializers.Serializer):
    supplier_order_id = serializers.CharField(max_length=80)
    actual_cost = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    tracking_number = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    carrier = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    tracking_url = serializers.URLField(max_length=500, required=False, allow_blank=True, default="")


class TrackingSerializer(serializers.Serializer):
    tracking_number = serializers.CharField(max_length=120)
    carrier = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    tracking_url = serializers.URLField(max_length=500, required=False, allow_blank=True, default="")


class PurchaseOrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = PurchaseOrderSerializer
    permission_classes = [RoleWritePermission]
    write_roles = BUYERS
    filterset_fields = ["status", "supplier", "order", "automatic"]
    search_fields = ["reference", "order__reference", "supplier_order_id", "tracking_number"]

    def get_queryset(self):
        qs = PurchaseOrder.objects.filter(client_id__in=accessible_client_ids(self.request.user)) \
            .select_related("order__customer", "supplier").prefetch_related("lines__order_item", "events__actor")
        if c := self.request.query_params.get("client"):
            qs = qs.filter(client_id=c)
        if self.request.query_params.get("queue") == "manual":
            from django.db.models import Q
            qs = qs.filter(Q(status=PurchaseOrder.Status.MANUAL) | Q(status=PurchaseOrder.Status.PLACING, automatic=False))
        if self.request.query_params.get("open") == "1":
            qs = qs.filter(status__in=list(PurchaseOrder.OPEN))
        return qs

    def _done(self, po):
        po.refresh_from_db()
        return Response(self.get_serializer(self.get_queryset().get(pk=po.pk)).data)

    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        po = self.get_object()
        if not po.connection:
            return Response({"detail": "This supplier has no API connection — place it manually."}, status=400)
        return self._done(services.retry(po, request.user))

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """Place despite a failed safety check (low profit, spend limit). Admins and store managers only."""
        if not (request.user.is_platform_admin or request.user.role in (Role.STORE_MANAGER, Role.CLIENT_OWNER)):
            return Response({"detail": "Only an administrator or store manager can override the checks."}, status=403)
        po = self.get_object()
        if po.order.is_demo:
            return Response({"detail": "Demo orders are never sent to suppliers."}, status=400)
        if not po.connection:
            return Response({"detail": "This supplier has no API connection — place it manually."}, status=400)
        return self._done(services.approve(po, request.user))

    @action(detail=True, methods=["post"], url_path="mark-placed")
    def mark_placed(self, request, pk=None):
        po = self.get_object()
        s = ManualSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self._done(services.mark_placed_manually(po, request.user, **s.validated_data))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        po = self.get_object()
        try:
            services.cancel(po, request.user, str(request.data.get("reason", "")))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        return self._done(po)

    @action(detail=True, methods=["post"], url_path="sync-tracking")
    def sync_tracking(self, request, pk=None):
        return self._done(services.sync_tracking(self.get_object()))

    @action(detail=True, methods=["post"])
    def claim(self, request, pk=None):
        try:
            return self._done(services.claim(self.get_object(), request.user))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)

    @action(detail=True, methods=["post"])
    def release(self, request, pk=None):
        return self._done(services.release(self.get_object(), request.user))

    @action(detail=True, methods=["post"], url_path="add-tracking")
    def add_tracking(self, request, pk=None):
        s = TrackingSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            return self._done(services.add_tracking(self.get_object(), request.user, **s.validated_data))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
