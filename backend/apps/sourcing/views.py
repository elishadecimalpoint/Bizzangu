from django.db import transaction
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core import audit
from apps.core.permissions import SUPPLIER_WRITERS
from apps.accounts.models import Role
from apps.core.viewsets import TenantPrimaryKeyRelatedField, TenantScopedViewSet
from apps.products.models import Product
from apps.suppliers.models import Supplier

from .models import Quotation, SourcingRequest

WRITERS = SUPPLIER_WRITERS | {Role.CLIENT_OWNER}


class QuotationSerializer(serializers.ModelSerializer):
    request = TenantPrimaryKeyRelatedField(queryset=SourcingRequest.objects.all())
    supplier = TenantPrimaryKeyRelatedField(queryset=Supplier.objects.all())
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    landed_unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True, allow_null=True)

    class Meta:
        model = Quotation
        fields = ["id", "request", "supplier", "supplier_name", "unit_price", "currency", "minimum_order_qty",
                  "shipping_estimate", "landed_unit_cost", "lead_time_days", "sample_available", "valid_until",
                  "terms", "notes", "is_selected", "created_at"]
        read_only_fields = ["is_selected"]

    def validate(self, attrs):
        req = attrs.get("request") or self.instance.request
        sup = attrs.get("supplier") or self.instance.supplier
        if req.client_id != sup.client_id:
            raise serializers.ValidationError("Supplier and request must belong to the same client.")
        return attrs


class SourcingRequestSerializer(serializers.ModelSerializer):
    product = TenantPrimaryKeyRelatedField(queryset=Product.objects.all(), required=False, allow_null=True)
    quotations = QuotationSerializer(many=True, read_only=True)

    class Meta:
        model = SourcingRequest
        fields = ["id", "client", "title", "product", "specifications", "target_quantity", "target_unit_price",
                  "currency", "destination_country", "needed_by", "status", "assigned_to", "notes", "quotations",
                  "created_at", "updated_at"]
        extra_kwargs = {"client": {"required": False}}


class SourcingRequestViewSet(TenantScopedViewSet):
    queryset = SourcingRequest.objects.prefetch_related("quotations__supplier")
    serializer_class = SourcingRequestSerializer
    write_roles = WRITERS
    filterset_fields = ["status", "assigned_to"]
    search_fields = ["title", "specifications"]


class QuotationViewSet(TenantScopedViewSet):
    queryset = Quotation.objects.select_related("request", "supplier")
    serializer_class = QuotationSerializer
    write_roles = WRITERS
    filterset_fields = ["request", "supplier", "is_selected"]

    def resolve_client(self, data, instance):
        req = data.get("request") or (instance.request if instance else None)
        return req.client if req else None

    def perform_create(self, serializer):
        self._check_tenant(serializer)
        obj = serializer.save(client=serializer.validated_data["request"].client)
        audit.record("quotation.create", obj)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def select(self, request, pk=None):
        """Approve this quotation: deselect others and mark the request approved."""
        quote = self.get_object()
        quote.request.quotations.exclude(pk=quote.pk).update(is_selected=False)
        quote.is_selected = True
        quote.save(update_fields=["is_selected", "updated_at"])
        req = quote.request
        req.status = SourcingRequest.Status.APPROVED
        req.save(update_fields=["status", "updated_at"])
        audit.record("quotation.select", quote, summary=f"Approved {quote.supplier.name} for {req.title}")
        return Response(SourcingRequestSerializer(req, context={"request": request}).data)
