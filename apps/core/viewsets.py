from django.forms.models import model_to_dict
from rest_framework import serializers, viewsets
from rest_framework.exceptions import PermissionDenied

from . import audit
from .permissions import RoleWritePermission
from .tenancy import accessible_client_ids


def _jsonable(d):
    return {k: (str(v) if v is not None and not isinstance(v, (int, float, bool, str)) else v) for k, v in d.items()}


class AuditedModelViewSet(viewsets.ModelViewSet):
    """ModelViewSet that writes an audit entry for every create/update/delete."""

    permission_classes = [RoleWritePermission]
    write_roles: set = set()

    def perform_create(self, serializer):
        obj = serializer.save()
        audit.record(f"{obj._meta.model_name}.create", obj)

    def perform_update(self, serializer):
        before = _jsonable(model_to_dict(serializer.instance))
        obj = serializer.save()
        after = _jsonable(model_to_dict(obj))
        diff = {k: {"from": before.get(k), "to": v} for k, v in after.items() if before.get(k) != v}
        audit.record(f"{obj._meta.model_name}.update", obj, changes=diff)

    def perform_destroy(self, instance):
        audit.record(f"{instance._meta.model_name}.delete", instance)
        instance.delete()


class TenantScopedViewSet(AuditedModelViewSet):
    """Restricts every query and write to the clients the user may access.

    Subclasses set ``tenant_field`` (default ``client``) to the lookup path from
    the model to the Client, e.g. ``product__client`` for child records.
    """

    tenant_field = "client"

    def get_queryset(self):
        qs = super().get_queryset()
        ids = accessible_client_ids(self.request.user)
        qs = qs.filter(**{f"{self.tenant_field}__in": ids})
        client_param = self.request.query_params.get("client")
        if client_param:
            qs = qs.filter(**{f"{self.tenant_field}": client_param})
        return qs

    def _check_tenant(self, serializer):
        client = self.resolve_client(serializer.validated_data, getattr(serializer, "instance", None))
        if client is None or client.pk not in accessible_client_ids(self.request.user):
            raise PermissionDenied("You do not have access to this client.")
        return client

    def resolve_client(self, data, instance):
        """Return the Client a write will belong to. Override for child models."""
        if "client" in data:
            return data["client"]
        if instance is not None:
            return instance.client
        user = self.request.user
        return user.client if user.client_id else None

    def create(self, request, *args, **kwargs):
        # Client users don't need to name their own client; fill it in before
        # validation so unique-per-client validators can run.
        user = request.user
        if self.tenant_field == "client" and user.client_id and "client" not in request.data:
            data = request.data.copy()
            data["client"] = user.client_id
            serializer = self.get_serializer(data=data)
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            from rest_framework import status
            from rest_framework.response import Response

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        client = self._check_tenant(serializer)
        extra = {}
        if self.tenant_field == "client" and "client" not in serializer.validated_data:
            extra["client"] = client
        obj = serializer.save(**extra)
        audit.record(f"{obj._meta.model_name}.create", obj)

    def perform_update(self, serializer):
        self._check_tenant(serializer)
        super().perform_update(serializer)


class TenantPrimaryKeyRelatedField(serializers.PrimaryKeyRelatedField):
    """A related-field whose choices are limited to the requesting user's clients."""

    def __init__(self, *args, tenant_field="client", **kwargs):
        self.tenant_field = tenant_field
        super().__init__(*args, **kwargs)

    def get_queryset(self):
        qs = super().get_queryset()
        request = self.context.get("request")
        if request is None:
            return qs.none()
        return qs.filter(**{f"{self.tenant_field}__in": accessible_client_ids(request.user)})
