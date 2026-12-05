from rest_framework import serializers

from apps.core.permissions import SUPPLIER_WRITERS
from apps.core.viewsets import TenantScopedViewSet

from .models import Supplier


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ["id", "client", "name", "source", "store_url", "external_supplier_id", "country",
                  "contact_name", "contact_email", "contact_phone", "shipping_methods",
                  "typical_dispatch_days", "verification_status", "verification_notes",
                  "is_active", "is_demo", "created_at", "updated_at"]
        extra_kwargs = {"client": {"required": False}}


class SupplierViewSet(TenantScopedViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    write_roles = SUPPLIER_WRITERS
    filterset_fields = ["source", "verification_status", "is_active", "country", "is_demo"]
    search_fields = ["name", "external_supplier_id", "contact_name"]
