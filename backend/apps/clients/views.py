from rest_framework import serializers

from apps.core.permissions import RoleWritePermission
from apps.core.tenancy import accessible_clients
from apps.core.viewsets import AuditedModelViewSet

from .models import Client


class ClientSerializer(serializers.ModelSerializer):
    service_package_name = serializers.CharField(source="service_package.name", default=None, read_only=True)

    class Meta:
        model = Client
        fields = ["id", "code", "business_name", "is_internal", "contact_person", "email", "phone",
                  "country", "service_package", "service_package_name", "monthly_fee", "currency",
                  "contract_start", "contract_end", "status", "assigned_staff", "notes",
                  "created_at", "updated_at"]


class ClientSafeSerializer(ClientSerializer):
    """What a client user may see about their own account (no internal notes or staff list)."""

    class Meta(ClientSerializer.Meta):
        fields = [f for f in ClientSerializer.Meta.fields if f not in ("notes", "assigned_staff", "is_internal")]
        read_only_fields = fields


class ClientViewSet(AuditedModelViewSet):
    """Only platform admins create or edit clients; everyone else reads what they can access."""

    permission_classes = [RoleWritePermission]
    write_roles: set = set()
    filterset_fields = ["status", "country", "is_internal"]
    search_fields = ["code", "business_name", "contact_person", "email"]

    def get_queryset(self):
        return accessible_clients(self.request.user).select_related("service_package")

    def get_serializer_class(self):
        return ClientSerializer if self.request.user.is_bizzangu_staff else ClientSafeSerializer
