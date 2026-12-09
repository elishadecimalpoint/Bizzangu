from rest_framework import serializers, viewsets

from .models import AuditLog
from .permissions import IsPlatformAdmin


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.username", default=None, read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "created_at", "actor", "actor_name", "client", "action",
                  "object_type", "object_id", "summary", "changes", "ip_address"]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("actor")
    serializer_class = AuditLogSerializer
    permission_classes = [IsPlatformAdmin]
    filterset_fields = ["action", "client", "actor", "object_type"]
    search_fields = ["summary", "object_id"]
